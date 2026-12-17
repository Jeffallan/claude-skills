"""No gating tool reads an ignore or config file the branch controls (review F85, F86, F87, F90).

Each gating check that runs a tool in a worktree at HEAD prepares it through one shared step, so the ignore and
config files the tool reads are the merge base's. One row per gating check and suppression route: a route the branch
adds must not hide a finding, and the same route at the base still applies. Each case runs the pinned real tool
(scripts/install-rubric-tools.sh); osv-scanner reads the online advisory database.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures" / "rubric" / "semgrep-1.186.0"
# planted by concatenation, so no scanner reading this repository finds a whole key in this file
KEY = "AKIA" + "Z7RXQ2MBN4KJ5WTY"
SECRET = {"src/config.py": f'AWS_KEY = "{KEY}"\n'}
DEFAULT = "[extend]\nuseDefault = true\n"
ALLOW = DEFAULT + '\n[allowlist]\npaths = ["src/config.py"]\n'
EXTENDS = {".gitleaks.toml": '[extend]\npath = "gitleaks-base.toml"\n'}

RULES = {
    "rules.yml": (FIXTURES / "rules.yml").read_text(),
    ".claude/workflow-config.json": json.dumps({"rubric": {"semgrepConfig": "rules.yml"}}),
}
EVAL = {"src/app.py": "def add(a, b):\n    return eval('a + b')\n"}
EVAL_NOSEM = {"src/app.py": "def add(a, b):\n    return eval('a + b')  # nosemgrep\n"}

LAYERS = {
    "layers.yml": (FIXTURES / "layers.yml").read_text(),
    ".claude/workflow-config.json": json.dumps({"rubric": {"layerRules": "layers.yml"}}),
    "src/web/views.py": "",
    "src/domain/money.py": "def cents(x):\n    return round(x * 100)\n",
}
BANNED = {"src/domain/money.py": "from src.web import views\n\n\ndef cents(x):\n    return views, x\n"}
BANNED_NOSEM = {
    "src/domain/money.py": "from src.web import views  # nosemgrep\n\n\ndef cents(x):\n    return views, x\n"
}
UNRELATED = {"src/app.py": "def add(a, b):\n    return b + a\n"}

SUMMARIZE = (  # 106 tokens to jscpd 5.4.3, over its 50-token default
    "def summarize(rows, key, limit):\n    total = 0\n    counted = 0\n    seen = {}\n    for row in rows:\n"
    "        value = row.get(key, 0)\n        if value is None or value < 0:\n            continue\n"
    '        total += value\n        counted += 1\n        seen[row["name"]] = seen.get(row["name"], 0) + value\n'
    "        if counted >= limit:\n            break\n    average = total / counted if counted else 0\n"
    '    return {"total": total, "count": counted, "average": average, "seen": seen}\n'
)
UTIL = {"src/util.py": SUMMARIZE}
COPY = {"src/report.py": SUMMARIZE.replace("summarize", "summarize_copy")}
JSCPD_IGNORE = json.dumps({"ignore": ["**/report.py"]})

PYYAML = {"requirements.txt": "jinja2==2.4.1\npyyaml==5.3\n"}
JINJA = {"requirements.txt": "jinja2==2.4.1\n"}

TANGLED = (
    "def tangled(x):\n    y = 0\n"
    + "".join(f"    if x == {i}:\n        y += {i}\n" for i in range(20))
    + "    return y\n"
)
COMPLEX = {"src/app.py": "def add(a, b):\n    return a + b\n\n\n" + TANGLED}
WHITELIST = {"whitelizard.txt": "src/app.py:tangled\n"}


def _commit(git_repo, files: dict[str, str], message: str) -> str:
    """Write the files and commit them, ignored ones included: a branch can track a file its own ignore hides."""
    for rel, text in files.items():
        git_repo.write(rel, text)
    git_repo.git("add", "-A", "-f")
    git_repo.git("commit", "-q", "-m", message)
    return git_repo.head()


def _run(check: str, root: Path, base: str):
    from rubric import lint, security, structure

    return {
        "secrets": security.secrets_check,
        "static-security": security.static_check,
        "layer-rules": lint.layers_check,
        "duplication": structure.duplication_check,
        "dependencies": security.deps_check,
        "complexity": structure.complexity_check,
    }[check](root, base)


# (check, files at the base, files the branch commits, status expected)
CASES = {
    # secrets: gitleaks reads the file the base .gitleaks.toml extends from the worktree it runs in (F86)
    "secrets-extended-file-branch": (
        "secrets",
        {**EXTENDS, "gitleaks-base.toml": DEFAULT},
        {"gitleaks-base.toml": ALLOW, **SECRET},
        "failed",
    ),
    "secrets-extended-file-base": ("secrets", {**EXTENDS, "gitleaks-base.toml": ALLOW}, SECRET, "passed"),
    "secrets-gitleaksignore-branch": (
        "secrets",
        {},
        {".gitleaksignore": "src/config.py:aws-access-token:1\n", **SECRET},
        "failed",
    ),
    "secrets-gitleaks-toml-branch": ("secrets", {}, {".gitleaks.toml": ALLOW, **SECRET}, "failed"),
    # static: semgrep's ERROR rules against the base
    "static-nosemgrep-branch": ("static-security", RULES, EVAL_NOSEM, "failed"),
    "static-semgrepignore-branch": ("static-security", RULES, {".semgrepignore": "src/\n", **EVAL}, "failed"),
    "static-gitignore-branch": ("static-security", RULES, {".gitignore": "src/app.py\n", **EVAL}, "failed"),
    "static-semgrepignore-base": ("static-security", {**RULES, ".semgrepignore": "src/\n"}, EVAL, "passed"),
    # layer rules: violations new since the base, nosemgrep comments and the branch's .semgrepignore ignored (F85)
    "layers-nosemgrep-branch": ("layer-rules", LAYERS, BANNED_NOSEM, "failed"),
    "layers-semgrepignore-branch": ("layer-rules", LAYERS, {".semgrepignore": "src/domain/\n", **BANNED}, "failed"),
    "layers-violation-at-base": ("layer-rules", {**LAYERS, **BANNED}, UNRELATED, "passed"),
    "layers-nosemgrep-at-base": ("layer-rules", {**LAYERS, **BANNED_NOSEM}, UNRELATED, "passed"),
    "layers-semgrepignore-base": ("layer-rules", {**LAYERS, ".semgrepignore": "src/domain/\n"}, BANNED, "passed"),
    # duplication: every file jscpd 5.4.3 takes ignores or its config from (F87)
    "duplication-gitignore-branch": ("duplication", UTIL, {".gitignore": "src/report.py\n", **COPY}, "failed"),
    "duplication-ignore-branch": ("duplication", UTIL, {".ignore": "src/report.py\n", **COPY}, "failed"),
    "duplication-jscpd-json-branch": ("duplication", UTIL, {".jscpd.json": JSCPD_IGNORE, **COPY}, "failed"),
    "duplication-config-jscpd-json-branch": (
        "duplication",
        UTIL,
        {".config/jscpd.json": JSCPD_IGNORE, **COPY},
        "failed",
    ),
    "duplication-config-dot-jscpd-json-branch": (
        "duplication",
        UTIL,
        {".config/.jscpd.json": JSCPD_IGNORE, **COPY},
        "failed",
    ),
    "duplication-package-json-branch": (
        "duplication",
        UTIL,
        {"package.json": json.dumps({"jscpd": json.loads(JSCPD_IGNORE)}), **COPY},
        "failed",
    ),
    "duplication-jscpd-json-base": ("duplication", {**UTIL, ".jscpd.json": JSCPD_IGNORE}, COPY, "passed"),
    "duplication-package-json-base": (
        "duplication",
        {**UTIL, "package.json": json.dumps({"jscpd": json.loads(JSCPD_IGNORE)})},
        COPY,
        "passed",
    ),
    # dependencies: a tracked folder named .gitignore never stops the scan (F90)
    "dependencies-gitignore-folder-branch": (
        "dependencies",
        JINJA,
        {"sub/.gitignore/keep.txt": "x\n", **PYYAML},
        "failed",
    ),
    "dependencies-ignore-branch": ("dependencies", JINJA, {".ignore": "requirements.txt\n", **PYYAML}, "failed"),
    # complexity: lizard reads ./whitelizard.txt
    "complexity-whitelizard-branch": ("complexity", {}, {**WHITELIST, **COMPLEX}, "failed"),
    "complexity-whitelizard-base": ("complexity", WHITELIST, COMPLEX, "passed"),
}


@pytest.mark.parametrize("check, at_base, on_branch, expected", CASES.values(), ids=CASES.keys())
def test_only_the_bases_ignore_and_config_files_apply(git_repo, check, at_base, on_branch, expected):
    base = _commit(git_repo, at_base, "base") if at_base else git_repo.head()
    _commit(git_repo, on_branch, "branch")
    before = git_repo.git("status", "--porcelain", "--untracked-files=all"), git_repo.head()
    record = _run(check, git_repo.root, base)
    assert record.status == expected, (record.reason, record.items)
    assert (git_repo.git("status", "--porcelain", "--untracked-files=all"), git_repo.head()) == before


@pytest.mark.parametrize(
    "check", ["secrets", "static-security", "layer-rules", "duplication", "dependencies", "complexity"]
)
def test_every_gating_tool_runs_in_the_one_prepared_worktree(git_repo, monkeypatch, check):
    """Each gating check opens its HEAD worktree through gitutil.prepared_head, never a bare worktree."""
    from rubric import gitutil, lint, security, structure

    calls = []
    real = gitutil.prepared_head

    def spy(*args, **kwargs):
        calls.append(args)
        return real(*args, **kwargs)

    for module in (lint, security, structure):
        monkeypatch.setattr(module, "prepared_head", spy)
    files = {
        "secrets": SECRET,
        "static-security": {**RULES, **EVAL},
        "layer-rules": {**LAYERS, **BANNED},
        "duplication": {**UTIL, **COPY},
        "dependencies": PYYAML,
        "complexity": COMPLEX,
    }[check]
    base = git_repo.head()
    _commit(git_repo, files, "branch")
    _run(check, git_repo.root, base)
    assert calls, f"{check} opened no prepared worktree"


# A branch path in the way of a base copy: a symlink, a file or a folder (review F96, F97) --------------------------


def _blocked(git_repo, at_base: dict[str, str], replace: dict[str, str | None], on_branch: dict[str, str]) -> str:
    """Commit `at_base`, then a branch that removes each path in `replace` and puts there a symlink to the target
    given (`->target`), a file (text) or a folder (None, holding keep.txt), plus `on_branch`."""
    base = _commit(git_repo, at_base, "base")
    for rel, what in replace.items():
        git_repo.git("rm", "-r", "-q", "--ignore-unmatch", rel)
        path = git_repo.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if what is None:
            path.mkdir()
            (path / "keep.txt").write_text("k\n")
        elif what.startswith("->"):
            path.symlink_to(what[2:])
        else:
            path.write_text(what)
    _commit(git_repo, on_branch, "branch")
    return base


SEMGREP_ALL = {"gen/.semgrepignore": "*\n", "gen/out.py": "X = 1\n"}
EXTENDS_MISSING = {".gitleaks.toml": '[extend]\npath = "cfg/extra.toml"\n', "cfg/keep.txt": "k\n"}

# (check, files at the base, branch paths to replace, files the branch commits, status expected)
BLOCKED = {
    # F96: a symlinked folder never carries a base suppression onto other code
    "static-symlink-inside": ("static-security", {**RULES, **SEMGREP_ALL}, {"gen": "->src"}, EVAL, "failed"),
    "static-symlink-outside": ("static-security", {**RULES, **SEMGREP_ALL}, {"gen": "->{outside}"}, EVAL, "failed"),
    "secrets-symlink-outside-delete": ("secrets", EXTENDS_MISSING, {"cfg": "->{outside}"}, SECRET, "failed"),
    # F97: a file or folder in the way of a base copy leaves the check measured
    "secrets-folder-over-gitleaksignore": (
        "secrets",
        {".gitleaksignore": "\n"},
        {".gitleaksignore": None},
        SECRET,
        "failed",
    ),
    "static-file-over-folder": (
        "static-security",
        {**RULES, "sub/.semgrepignore": "\n"},
        {"sub": "x = 1\n"},
        EVAL,
        "failed",
    ),
    "dependencies-folder-over-osv-toml": (
        "dependencies",
        {**JINJA, "osv-scanner.toml": "\n"},
        {"osv-scanner.toml": None},
        PYYAML,
        "failed",  # osv-scanner 2.7.1 stops on a folder named osv-scanner.toml, so the folder itself fails
    ),
    "complexity-folder-over-whitelizard": (
        "complexity",
        {"whitelizard.txt": "\n"},
        {"whitelizard.txt": None},
        COMPLEX,
        "failed",
    ),
    # jscpd reads the next config when .jscpd.json is not a file, so the branch's own config would apply
    "duplication-folder-over-jscpd-json": (
        "duplication",
        {**UTIL, ".jscpd.json": "{}"},
        {".jscpd.json": None},
        {".config/jscpd.json": JSCPD_IGNORE, **COPY},
        "failed",
    ),
}


@pytest.mark.parametrize("check, at_base, replace, on_branch, expected", BLOCKED.values(), ids=BLOCKED.keys())
def test_a_branch_path_in_the_way_never_redirects_or_stops_the_step(
    git_repo, tmp_path, check, at_base, replace, on_branch, expected
):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "extra.toml").write_text("kept\n")
    replace = {rel: what.replace("{outside}", str(outside)) if what else what for rel, what in replace.items()}
    base = _blocked(git_repo, at_base, replace, on_branch)
    record = _run(check, git_repo.root, base)
    assert record.status == expected, (record.reason, record.items)
    assert sorted(p.name for p in outside.iterdir()) == ["extra.toml"], "the step wrote outside the worktree"
    assert (outside / "extra.toml").read_text() == "kept\n", "the step changed a file outside the worktree"
    if check in ("duplication", "dependencies"):
        assert record.items == [".jscpd.json" if check == "duplication" else "osv-scanner.toml"], record.items
