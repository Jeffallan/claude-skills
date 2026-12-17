"""Supply-chain and configuration checks from intake:testing-owasp, read from the repository's own files.

OWASP Top 10 2025: A02 Security Misconfiguration and A03 Software Supply Chain Failures.
"""

import json
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
SITE_CONFIG = (ROOT / "site" / "astro.config.mjs").read_text(encoding="utf-8")


def _uses(text: str) -> list[str]:
    return re.findall(r"^\s*(?:- )?uses:\s*(\S+)", text, re.M)


@pytest.mark.parametrize("workflow", WORKFLOWS, ids=[w.name for w in WORKFLOWS])
def test_A03_every_third_party_action_is_pinned_to_a_commit(workflow: Path) -> None:
    for action in _uses(workflow.read_text(encoding="utf-8")):
        assert action.startswith("./") or re.search(r"@[0-9a-f]{40}$", action), action


def _runs_pull_request_code(text: str) -> bool:
    """A `pull_request_target` workflow holds the base repository's token, so it must check no code out."""
    checks_out = any("checkout" in action for action in _uses(text)) or re.search(r"\b(git|gh pr) checkout\b", text)
    return "pull_request_target" in text and bool(checks_out)


@pytest.mark.parametrize("workflow", WORKFLOWS, ids=[w.name for w in WORKFLOWS])
def test_A02_no_workflow_runs_pull_request_code_with_the_base_repository_token(workflow: Path) -> None:
    assert not _runs_pull_request_code(workflow.read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    ("trigger", "step", "caught"),
    [
        ("pull_request_target", "- uses: actions/checkout@" + "0" * 40, True),
        ("pull_request_target", "- run: gh pr checkout 1", True),
        ("pull_request_target", "- run: gh api repos/o/r/issues", False),
        ("pull_request", "- uses: actions/checkout@" + "0" * 40, False),
    ],
)
def test_A02_a_pull_request_target_workflow_is_caught_only_when_it_checks_code_out(
    trigger: str, step: str, caught: bool
) -> None:
    text = f"on:\n  {trigger}:\njobs:\n  a:\n    steps:\n      {step}\n"
    assert _runs_pull_request_code(text) is caught


@pytest.mark.parametrize("workflow", WORKFLOWS, ids=[w.name for w in WORKFLOWS])
def test_A03_no_workflow_pipes_a_download_into_a_shell(workflow: Path) -> None:
    assert not re.search(r"(curl|wget)[^\n|]*\|\s*(sudo\s+)?(ba)?sh", workflow.read_text(encoding="utf-8"))


def test_A03_lockfile_for_the_site_is_committed() -> None:
    assert (ROOT / "site" / "package-lock.json").is_file()


def _third_party_imports(paths: list[Path]) -> set[str]:
    import ast
    import sys

    found: set[str] = set()
    for path in paths:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                found.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                found.add(node.module.split(".")[0])
    local = {"ticket_guard", "rubric", "__future__"} | {path.stem for path in (ROOT / "scripts").glob("*.py")}
    return found - set(sys.stdlib_module_names) - local


def test_A03_the_shipped_guard_imports_the_standard_library_only() -> None:
    for package in ("ticket_guard", "rubric"):
        assert _third_party_imports(list((ROOT / "runtime" / package).glob("*.py"))) == set(), package


def test_A03_the_scripts_import_the_standard_library_only() -> None:
    # #513 removed migrate-frontmatter.py, the one script that imported an unpinned package (PyYAML).
    assert _third_party_imports(list((ROOT / "scripts").glob("*.py"))) == set()
    assert not (ROOT / "scripts" / "migrate-frontmatter.py").exists()


def test_A03_F004_site_bundles_mermaid_at_an_exact_version_and_imports_no_script_by_url() -> None:
    """F-004, fixed in #417: the library comes from the lockfile, not from a CDN address."""
    assert not re.search(r"import\s[^;\n]*\bfrom\s+['\"]https?://", SITE_CONFIG)
    site = json.loads((ROOT / "site" / "package.json").read_text(encoding="utf-8"))
    assert re.fullmatch(r"\d+\.\d+\.\d+", site["dependencies"]["mermaid"])
