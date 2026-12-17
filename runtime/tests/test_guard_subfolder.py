"""Every guard command does from a subfolder what it does from the repository root."""

import subprocess
import tarfile

from conftest import commit_plan
from rubric import plan, specstatus
from test_guard_current_state import SD_WITH_SOURCES, SOURCES_WARNING, with_state
from test_guard_docs import drift_repo, with_docs
from test_guard_review import A_MD, ASSUMPTIONS, NO_ROWS, ONE_ROW

PLAN = "docs/specs/todo/demo/implementation-plan.md"
SWAPPED = "def add(a, b):\n    return b + a\n"


def guard(*args):
    from rubric.__main__ import main

    if args[0] == "commit-plan":  # removed from guard in v0.6.0; rubric.plan.commit does the same work
        return commit_plan(*args[1:])
    return main(list(args))


def from_root_and(sub, git_repo, monkeypatch, capsys, *args):
    """(exit code, stdout, stderr) of the same command run from the root, then from `sub`."""
    got = []
    for folder in (git_repo.root, git_repo.root / sub):
        monkeypatch.chdir(folder)
        capsys.readouterr()
        code = guard(*args)
        out = capsys.readouterr()
        got.append((code, out.out, out.err))
    return got


def blocked(git_repo, name):
    return git_repo.guard.parent / "rubric" / "blocked" / name


# block ----------------------------------------------------------------------------


def test_block_from_a_subfolder_saves_and_restores_tracked_changes_in_and_outside_it(git_repo, monkeypatch, capsys):
    git_repo.write("src/app.py", SWAPPED)
    git_repo.write("tests/test_app.py", "def test_add():\n    assert 1 + 2 == 3\n")
    monkeypatch.chdir(git_repo.root / "src")

    assert guard("block", "T1", "stuck") == 0

    patch = blocked(git_repo, "T1.patch").read_text()
    assert "src/app.py" in patch and "tests/test_app.py" in patch
    assert (git_repo.root / "src/app.py").read_text() == "def add(a, b):\n    return a + b\n"
    assert "from src.app import add" in (git_repo.root / "tests/test_app.py").read_text()
    git_repo.git("apply", str(blocked(git_repo, "T1.patch")))  # the saved names are root-relative
    assert (git_repo.root / "src/app.py").read_text() == SWAPPED
    assert (git_repo.root / "tests/test_app.py").read_text() == "def test_add():\n    assert 1 + 2 == 3\n"


def test_block_from_a_subfolder_saves_untracked_files_in_and_outside_it_under_root_names(git_repo, monkeypatch, capsys):
    git_repo.write("src/new.py", "x = 1\n")
    git_repo.write("top-new.txt", "n\n")
    monkeypatch.chdir(git_repo.root / "src")

    assert guard("block", "T1", "stuck") == 0

    with tarfile.open(blocked(git_repo, "T1-untracked.tar.gz")) as tar:
        assert sorted(tar.getnames()) == ["src/new.py", "top-new.txt"]
    assert not (git_repo.root / "src/new.py").exists() and not (git_repo.root / "top-new.txt").exists()
    assert git_repo.git("status", "--porcelain") == ""  # the Blocked row is committed, nothing else is left


def test_block_from_a_subfolder_keeps_only_the_added_rows_of_the_assumptions_file(git_repo, monkeypatch, capsys):
    git_repo.write(A_MD, ASSUMPTIONS + ONE_ROW)
    git_repo.commit("T0 records demo:R1")
    git_repo.write("src/app.py", "x = 1\n")
    git_repo.write(A_MD, ASSUMPTIONS + NO_ROWS)  # the ticket deletes a recorded row
    monkeypatch.chdir(git_repo.root / "src")

    assert guard("block", "T1", "stuck") == 0

    assert "| demo:R1 |" in (git_repo.root / A_MD).read_text()


def test_block_from_a_folder_the_restore_deletes_still_writes_the_blocked_row(git_repo, monkeypatch, capsys):
    git_repo.write("newdir/n.py", "x = 1\n")
    git_repo.git("add", "newdir")  # staged, so the reset removes the folder the command runs from
    monkeypatch.chdir(git_repo.root / "newdir")

    assert guard("block", "T1", "stuck") == 0

    monkeypatch.chdir(git_repo.root)
    assert "newdir/n.py" in blocked(git_repo, "T1.patch").read_text()
    assert "| T1 | Blocked" in (git_repo.root / PLAN).read_text()
    assert git_repo.git("status", "--porcelain") == ""


def test_block_from_a_subfolder_of_a_linked_worktree_restores_that_worktree_only(
    git_repo, monkeypatch, capsys, tmp_path
):
    wt = tmp_path / "wt"
    git_repo.git("worktree", "add", "-q", "-b", "side", str(wt))
    (wt / "tests/test_app.py").write_text("def test_add():\n    assert 1 + 2 == 3\n")
    (wt / "top-new.txt").write_text("n\n")
    git_repo.write("src/app.py", SWAPPED)  # the main worktree's own uncommitted work
    monkeypatch.chdir(wt / "src")

    assert guard("block", "T1", "stuck") == 0

    assert "from src.app import add" in (wt / "tests/test_app.py").read_text()
    assert not (wt / "top-new.txt").exists()
    assert (git_repo.root / "src/app.py").read_text() == SWAPPED


# the checks -------------------------------------------------------------------------


# specs and the plan -------------------------------------------------------------------


def test_spec_status_from_a_subfolder_lists_the_specs_the_root_lists(git_repo, monkeypatch, capsys):
    monkeypatch.setattr(specstatus, "gh_pr", lambda cwd, branch: None)

    root, sub = from_root_and("src", git_repo, monkeypatch, capsys, "spec-status")

    assert root[0] == 0 and "| demo | Planned |" in root[1]
    assert sub == root


def test_commit_plan_from_a_subfolder_commits_the_blocked_row(git_repo, monkeypatch, capsys):
    plan.set_status(git_repo.root / PLAN, "T2", "Blocked", "x")
    monkeypatch.chdir(git_repo.root / "src")

    assert guard("commit-plan", "demo") == 0

    assert git_repo.git("status", "--porcelain") == ""
    assert git_repo.git("show", "--name-only", "--format=%s", "HEAD").split("\n") == [
        "docs(demo): record Blocked rows in the plan",
        "",
        PLAN,
    ]


def test_commit_plan_from_a_subfolder_refuses_a_deleted_changed_row_as_it_does_from_the_root(
    git_repo, monkeypatch, capsys
):
    git_repo.write(A_MD, ASSUMPTIONS + ONE_ROW)
    git_repo.commit("T1 records demo:R1")
    git_repo.write(A_MD, ASSUMPTIONS + NO_ROWS)

    root, sub = from_root_and("src", git_repo, monkeypatch, capsys, "commit-plan", "demo")

    assert root[0] == 1 and f"{A_MD} lacks changed-assumption row demo:R1 that HEAD has" in root[2]
    assert sub == root


# docs ---------------------------------------------------------------------------------


def test_current_state_check_from_a_subfolder_prints_what_the_root_prints(git_repo, monkeypatch, capsys):
    with_state(git_repo, sd=SD_WITH_SOURCES)
    guard("current-state")
    git_repo.write("src/extra.py", "def extra():\n    return 1\n")
    git_repo.commit("add extra")

    root, sub = from_root_and("src", git_repo, monkeypatch, capsys, "current-state", "--check")

    assert root == (0, "fresh\n" + SOURCES_WARNING.format(files="src/extra.py"), "")
    assert sub == root


def test_docs_check_from_a_subfolder_reports_the_problems_the_root_reports(git_repo, monkeypatch, capsys):
    with_docs(git_repo)
    git_repo.write("docs/security/auth.md", "---\nrelated: [gone.md]\n---\n# Auth\n\n`src/app.py::nope`\n")

    root, sub = from_root_and("src", git_repo, monkeypatch, capsys, "docs-check")

    assert root[0] == 1 and "security/auth.md: related doc gone.md does not exist" in root[2]
    assert "security/auth.md: cites src/app.py::nope, but nope is not in src/app.py" in root[2]
    assert sub == root


def test_docs_drift_from_a_subfolder_lists_the_drift_the_root_lists(git_repo, monkeypatch, capsys):
    drift_repo(git_repo)
    git_repo.write("src/app.py", SWAPPED + "\n\ndef mul(a, b):\n    return a * b\n")
    git_repo.commit("change add")

    root, sub = from_root_and("src", git_repo, monkeypatch, capsys, "docs-drift", "--json")

    assert root[0] == 0 and '"doc": "architecture/api.md"' in root[1]
    assert sub == root


# the shared helper ----------------------------------------------------------------------


def test_a_repository_created_inside_a_folder_asked_about_before_becomes_its_root(git_repo):
    from rubric.gitutil import top

    inner = git_repo.root / "vendor"
    inner.mkdir()
    assert top(inner) == git_repo.root
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=inner, check=True)

    assert top(inner) == inner
