"""Security deltas against the merge base: new secrets (gitleaks), new static findings (semgrep) and new vulnerable
dependencies (osv-scanner).

Raw reports go to a temporary folder outside the repository: gitleaks' carries the secret unless redacted, and
semgrep's quotes the matched code. Records keep files, lines, rule ids and vulnerability ids, never a value.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile

from rubric import settings
from rubric.gitutil import at_base, git, not_files, prepared_head
from rubric.result import FAILED, NOT_APPLICABLE, NOT_MEASURED, PASSED, Check, Result, Tool, lookup, missing

GITLEAKS = Tool("gitleaks", "brew install gitleaks, or a release from github.com/gitleaks/gitleaks (8.30.1)")
SEMGREP = Tool("semgrep", "uv tool install semgrep==1.186.0", pypi="semgrep", pin="1.186.0")
OSV = Tool("osv-scanner", "go install github.com/google/osv-scanner/v2/cmd/osv-scanner@v2.7.1")
DEFAULT_SEMGREP_CONFIG = "p/default"  # owner decision row 32; a local rule file keeps semgrep off the network
NO_PACKAGES = 128  # osv-scanner 2.7.1: "No package sources found"
DEFAULT_GITLEAKS = "[extend]\nuseDefault = true\n"  # gitleaks' own rules, when the merge base has no .gitleaks.toml


def _scratch() -> tempfile.TemporaryDirectory[str]:
    return tempfile.TemporaryDirectory(prefix="rubric-security-")


def secrets_check(cwd: Path, base: str) -> Result:
    """Gating: gitleaks finds no secret in the commits since `base`. Never `detect` or `protect`."""
    prefix = lookup(GITLEAKS)
    if prefix is None:
        return missing(secrets, GITLEAKS)
    with _scratch() as folder:
        return _secrets(prefix, cwd, base, Path(folder))


def _secrets(prefix: list[str], cwd: Path, base: str, scratch: Path) -> Result:
    report = scratch / "gitleaks.json"
    # The suppressions the merge base had, never the branch's: its .gitleaks.toml (through GITLEAKS_CONFIG, which
    # outranks the repository's file) and its .gitleaksignore; gitleaks:allow comments are ignored, since a scan of
    # the branch's commits reads only lines the branch wrote.
    ignore = scratch / "ignore"
    ignore.mkdir()
    if (kept := at_base(cwd, base, ".gitleaksignore")) is not None:
        (ignore / ".gitleaksignore").write_bytes(kept)
    config = scratch / "gitleaks.toml"
    config.write_bytes(at_base(cwd, base, ".gitleaks.toml") or DEFAULT_GITLEAKS.encode())
    argv = [*prefix, "git", f"--log-opts={base}..HEAD", "--redact", "--report-format", "json"]
    argv += ["--report-path", str(report), "--exit-code", "1"]
    argv += ["--ignore-gitleaks-allow", "--gitleaks-ignore-path", str(ignore)]
    env = {**os.environ, "GITLEAKS_CONFIG": str(config)}
    # gitleaks also reads <cwd>/.gitleaksignore and the files a config extends, so it runs in a worktree at HEAD
    # holding the base's copies only
    with prepared_head(cwd, base) as wt:
        proc = subprocess.run(argv, cwd=wt, capture_output=True, text=True, check=False, env=env)
    command = shlex.join(argv)
    if proc.returncode == 0:
        return secrets.result(PASSED, "no secret in the commits since the base", command, 0)
    if proc.returncode != 1:
        return secrets.result(NOT_MEASURED, f"gitleaks exited {proc.returncode}", command, proc.returncode)
    try:
        found = json.loads(report.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return secrets.result(FAILED, "gitleaks found secrets; its report could not be read", command, 1)
    items = sorted({f"{f['File']}:{f['StartLine']} {f['RuleID']}" for f in found})
    return secrets.result(FAILED, f"{len(items)} secret(s) in the commits since the base", command, 1, items)


def _semgrep(cwd: Path, base: str, check: Check, gate: bool) -> Result:
    prefix = lookup(SEMGREP)
    if prefix is None:
        return missing(check, SEMGREP)
    config = settings.get(cwd, "rubric.semgrepConfig") or DEFAULT_SEMGREP_CONFIG
    # nosemgrep comments never count: one the base had sits on a finding the baseline already holds
    severity = ["--severity", "ERROR", "--error"] if gate else []
    argv = [*prefix, "scan", "--baseline-commit", base, *severity, "--disable-nosem", "--metrics=off", "--json"]
    argv += ["--config", config]
    with prepared_head(cwd, base, commit=True) as wt:  # semgrep's baseline scan needs a clean tree
        proc = subprocess.run(argv, cwd=wt, capture_output=True, text=True, check=False)
    command = shlex.join(argv)
    try:
        results = json.loads(proc.stdout)["results"]
    except (ValueError, KeyError, TypeError):
        return check.result(
            NOT_MEASURED, f"semgrep exited {proc.returncode} with no readable JSON", command, proc.returncode
        )
    if proc.returncode not in (0, 1):
        return check.result(NOT_MEASURED, f"semgrep exited {proc.returncode}", command, proc.returncode)
    wanted = ("ERROR",) if gate else ("WARNING",)
    items = [
        f"{r['path']}:{r['start']['line']} {r['check_id']}" for r in results if r["extra"].get("severity") in wanted
    ]
    if items:
        what = "new ERROR finding(s)" if gate else "new WARNING finding(s), shown only"
        return check.result(FAILED, f"{len(items)} {what}", command, proc.returncode, items)
    return check.result(PASSED, "no new ERROR finding" if gate else "no new WARNING finding", command, proc.returncode)


def static_check(cwd: Path, base: str) -> Result:
    """Gating: semgrep finds no ERROR finding the base did not have."""
    return _semgrep(cwd, base, static, gate=True)


def warnings_check(cwd: Path, base: str) -> Result:
    """Shown only: the WARNING findings new since the base."""
    return _semgrep(cwd, base, warnings, gate=False)


def _relative(path: str, root: Path) -> str:
    """osv-scanner 2.7.1 prints `source.path` absolute, under the folder it scanned; compare it relative to that."""
    p = Path(path)
    if p.is_absolute():
        for folder in (root, root.resolve()):
            if p.is_relative_to(folder):
                return p.relative_to(folder).as_posix()
    return p.as_posix()


def _vulns(
    prefix: list[str], cwd: Path, sha: str, base: str
) -> tuple[int, dict[tuple[str, str, str], str] | None, str]:
    """(exit code, each (lockfile, package, id) at `sha` mapped to `<lockfile> <package>@<version>: <id>`, or None
    when unreadable, the command). The key leaves out the version, so a bump keeping the same advisory is not new."""
    argv = [*prefix, "scan", "source", "-r", "--format", "json", "."]
    # osv-scanner skips what .gitignore matches; with none, every tracked lockfile is scanned at both commits
    with prepared_head(cwd, base, sha=sha) as wt:
        proc = subprocess.run(argv, cwd=wt, capture_output=True, text=True, check=False)
    if proc.returncode == NO_PACKAGES:
        return proc.returncode, {}, shlex.join(argv)
    try:
        results = json.loads(proc.stdout)["results"]
        found = {
            (lock, p["package"]["name"], v["id"]): f"{lock} {p['package']['name']}@{p['package']['version']}: {v['id']}"
            for r in results
            for lock in [_relative(r["source"]["path"], wt)]
            for p in r.get("packages", [])
            for v in p.get("vulnerabilities", [])
        }
    except (ValueError, KeyError, TypeError):
        return proc.returncode, None, shlex.join(argv)
    return proc.returncode, found, shlex.join(argv)


def deps_check(cwd: Path, base: str) -> Result:
    """Gating: osv-scanner finds no vulnerability id at head that the base did not have."""
    prefix = lookup(OSV)
    if prefix is None:
        return missing(deps, OSV)
    # osv-scanner stops on one, which would leave the check unmeasured
    if blocked := not_files(cwd, "osv-scanner.toml"):
        reason = "the branch put a folder or symlink where osv-scanner reads osv-scanner.toml"
        return deps.result(FAILED, reason, items=blocked)
    code, at_head, command = _vulns(prefix, cwd, git(cwd, "rev-parse", "HEAD"), base)
    if code == NO_PACKAGES:
        return deps.result(NOT_APPLICABLE, "no lockfile osv-scanner reads", command, code)
    base_code, at_start, _ = _vulns(prefix, cwd, base, base)
    if at_head is None or at_start is None or code not in (0, 1) or base_code not in (0, 1, NO_PACKAGES):
        return deps.result(
            NOT_MEASURED, f"osv-scanner exited {code} at head and {base_code} at the base", command, code
        )
    new = sorted(at_head[key] for key in at_head.keys() - at_start.keys())
    command += " (in worktrees at HEAD and at the base)"
    if new:
        return deps.result(FAILED, f"{len(new)} vulnerability id(s) new since the base", command, code, new)
    return deps.result(PASSED, "no vulnerability id new since the base", command, code)


secrets = Check("secrets", True, lambda ctx, c: secrets_check(ctx.cwd, ctx.base))
static = Check("static-security", True, lambda ctx, c: static_check(ctx.cwd, ctx.base))
warnings = Check("security-warnings", False, lambda ctx, c: warnings_check(ctx.cwd, ctx.base))
deps = Check("dependencies", True, lambda ctx, c: deps_check(ctx.cwd, ctx.base))
