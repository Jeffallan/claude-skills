import json
import subprocess
import tarfile

import pytest
from ticket_guard import evidence, marker, plan
from ticket_guard.__main__ import main


def rows(git_repo):
    return plan.status_rows(git_repo.root / "docs/specs/todo/demo/implementation-plan.md")


def test_block_saves_work_restores_start_and_clears_marker(git_repo, capsys):
    git_repo.write(
        "docs/specs/todo/demo/implementation-plan.md",
        git_repo.root.joinpath("docs/specs/todo/demo/implementation-plan.md")
        .read_text()
        .replace("| T3 | Pending | - | - |", "| T3 | Blocked | - | earlier block |"),
    )
    start = marker.start(git_repo.root, "demo", "T1", "goal")["start_sha"]
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    git_repo.write("src/new.py", "NEW = 1\n")
    git_repo.write("tests/test_new.py", "def test_new():\n    assert False\n")

    assert main(["block", "T1", "contradicts the spec"]) == 0

    blocked = git_repo.guard / "blocked"
    patch = (blocked / "T1.patch").read_text()
    assert "return 0" in patch and "implementation-plan" not in patch
    with tarfile.open(blocked / "T1-untracked.tar.gz") as tar:
        assert sorted(tar.getnames()) == ["src/new.py", "tests/test_new.py"]
    assert git_repo.git("rev-parse", "HEAD~1") == start
    assert git_repo.git("log", "-1", "--format=%s") == "docs(demo): record Blocked rows in the plan"
    assert git_repo.git("show", "--name-only", "--format=", "HEAD") == "docs/specs/todo/demo/implementation-plan.md"
    assert git_repo.git("status", "--porcelain") == ""
    assert "committed the Blocked row" in capsys.readouterr().out
    assert "return a + b" in (git_repo.root / "src/app.py").read_text()
    assert not (git_repo.root / "src/new.py").exists()
    assert rows(git_repo)["T1"] == ["T1", "Blocked", "-", "contradicts the spec"]
    assert rows(git_repo)["T3"][1:] == ["Blocked", "-", "earlier block"]
    assert marker.read(git_repo.root) is None
    events = [r["event"] for r in evidence.records(git_repo.root, "T1")]
    assert events[-2:] == ["blocked", "marker_clear"]

    # the saved work re-applies cleanly
    git_repo.git("apply", str(blocked / "T1.patch"))
    assert "return 0" in (git_repo.root / "src/app.py").read_text()


def test_block_refuses_when_head_moved_past_start(git_repo, capsys):
    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write("x.txt", "x")
    git_repo.commit("unexpected")
    assert main(["block", "T1", "why"]) == 1
    assert "HEAD has moved past the start SHA" in capsys.readouterr().err
    assert marker.read(git_repo.root) is not None
    assert (git_repo.root / "x.txt").exists()
    assert rows(git_repo)["T1"][1] == "Pending"


def test_block_a_dependent_writes_only_the_row(git_repo, capsys):
    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write("src/app.py", "wip\n")
    assert main(["block", "T2", "depends on T1"]) == 0
    assert rows(git_repo)["T2"][1:] == ["Blocked", "-", "depends on T1"]
    assert marker.read(git_repo.root)["ticket"] == "T1"
    assert (git_repo.root / "src/app.py").read_text() == "wip\n"
    assert evidence.records(git_repo.root, "T2")[-1]["event"] == "blocked"
    assert "implementation-plan.md" in git_repo.git("status", "--porcelain")  # T1 holds the marker: not committed


def test_block_without_marker_finds_the_plan(git_repo, capsys):
    assert main(["block", "T3", "needs a decision"]) == 0
    assert rows(git_repo)["T3"][1] == "Blocked"
    assert main(["block", "T9", "x"]) == 1
    assert "T9" in capsys.readouterr().err


def test_block_escapes_pipes_in_the_reason(git_repo):
    assert main(["block", "T3", "a | b"]) == 0
    assert rows(git_repo)["T3"][3] == "a \\| b"


def test_decide_appends_to_the_log(git_repo, capsys, monkeypatch):
    monkeypatch.setenv("CLAUDE_SESSION_ID", "sess-9")
    git_repo.write(
        "docs/specs/todo/demo/review/rollup.md", "| ID | Tier | Claim |\n|---|---|---|\n| F3 | blocking | x |\n"
    )
    git_repo.commit("review")
    assert main(["block", "T2", "needs a decision"]) == 0
    assert main(["decide", "F3", "wontfix", "--spec", "demo"]) == 0
    assert main(["decide", "T2", "accepted", "--spec", "demo"]) == 0
    lines = (git_repo.guard / "decisions.jsonl").read_text().splitlines()
    first = json.loads(lines[0])
    assert (first["row"], first["status"], first["session_id"], first["spec"]) == (
        "F3",
        "wontfix",
        "sess-9",
        "demo",
    )
    assert first["at"]
    from ticket_guard import decisions

    assert decisions.latest(git_repo.root, "demo") == {
        "F3": "wontfix",
        "T2": "accepted",
    }


def test_decide_rejects_unknown_status_and_goal_mode(git_repo, capsys):
    assert main(["decide", "F3", "fixed-verified"]) == 1
    assert "wontfix" in capsys.readouterr().err
    marker.start(git_repo.root, "demo", "T1", "goal")
    assert main(["decide", "F3", "wontfix"]) == 1
    assert "attended" in capsys.readouterr().err
    assert not (git_repo.guard / "decisions.jsonl").exists()


def test_block_with_a_lost_marker_saves_and_restores_from_evidence(git_repo, capsys):
    start = marker.start(git_repo.root, "demo", "T1", "goal")["start_sha"]
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    git_repo.write("src/new.py", "NEW = 1\n")
    marker.path(git_repo.root).unlink()  # lost mid-ticket, no logged clear

    assert main(["block", "T1", "marker lost"]) == 0

    blocked = git_repo.guard / "blocked"
    assert "return 0" in (blocked / "T1.patch").read_text()
    with tarfile.open(blocked / "T1-untracked.tar.gz") as tar:
        assert tar.getnames() == ["src/new.py"]
    assert git_repo.git("rev-parse", "HEAD~1") == start  # the Blocked row's own commit
    assert "return a + b" in (git_repo.root / "src/app.py").read_text()
    assert not (git_repo.root / "src/new.py").exists()
    assert rows(git_repo)["T1"][1:] == ["Blocked", "-", "marker lost"]
    recs = evidence.records(git_repo.root, "T1")
    assert [r["event"] for r in recs[-2:]] == ["blocked", "marker_clear"]
    assert recs[-1]["lost"] is True


def test_block_with_start_and_no_evidence(git_repo, capsys):
    start = git_repo.head()
    git_repo.write("src/app.py", "wip\n")
    assert main(["block", "T3", "why", "--start", start]) == 0
    assert "return a + b" in (git_repo.root / "src/app.py").read_text()
    assert (git_repo.guard / "blocked/T3.patch").read_text().count("wip") == 1


def test_block_with_a_lost_marker_refuses_when_head_moved(git_repo, capsys):
    marker.start(git_repo.root, "demo", "T1", "goal")
    marker.path(git_repo.root).unlink()
    git_repo.write("x.txt", "x")
    git_repo.commit("unexpected")
    assert main(["block", "T1", "why"]) == 1
    assert "HEAD has moved past the start SHA" in capsys.readouterr().err
    assert (git_repo.root / "x.txt").exists()
    assert rows(git_repo)["T1"][1] == "Pending"


def test_block_start_refuses_while_another_ticket_holds_the_marker(git_repo, capsys):
    start = marker.start(git_repo.root, "demo", "T1", "goal")["start_sha"]
    git_repo.write("src/app.py", "wip\n")
    assert main(["block", "T2", "why", "--start", start]) == 1
    assert "T1" in capsys.readouterr().err
    assert (git_repo.root / "src/app.py").read_text() == "wip\n"


def test_block_without_marker_commits_the_row(git_repo, capsys):
    before = git_repo.head()
    assert main(["block", "T3", "needs a decision"]) == 0
    assert git_repo.git("rev-parse", "HEAD~1") == before
    assert git_repo.git("status", "--porcelain") == ""


def test_block_leaves_the_row_uncommitted_when_other_files_are_dirty(git_repo, capsys):
    git_repo.write("notes.txt", "mine\n")
    before = git_repo.head()
    assert main(["block", "T3", "needs a decision"]) == 0
    assert git_repo.head() == before
    assert rows(git_repo)["T3"][1] == "Blocked"
    assert "guard commit-plan demo" in capsys.readouterr().out


def questions(git_repo):
    lines = (git_repo.root / "docs/specs/todo/demo/implementation-plan.md").read_text().splitlines()
    return plan.question_rows(lines)


def test_block_question_lands_in_the_same_commit(git_repo, capsys):
    before = git_repo.head()
    assert main(["block", "T3", "question: which a | b?", "--question", "Use a | b?"]) == 0
    assert git_repo.git("rev-parse", "HEAD~1") == before
    assert git_repo.git("status", "--porcelain") == ""
    assert rows(git_repo)["T3"][1] == "Blocked"
    assert questions(git_repo) == [["1", "T3", "Use a \\| b?", "attended"]]
    marker.start(git_repo.root, "demo", "T1", "goal")
    assert main(["block", "T1", "question: next", "--question", "Second?"]) == 0
    assert questions(git_repo)[1] == ["2", "T1", "Second?", "goal"]
    assert git_repo.git("status", "--porcelain") == ""


def test_block_question_refuses_without_an_open_questions_table(git_repo, capsys):
    path = git_repo.root / "docs/specs/todo/demo/implementation-plan.md"
    git_repo.write(path.relative_to(git_repo.root).as_posix(), path.read_text().split("## Open questions")[0])
    git_repo.commit("drop questions")
    before = git_repo.head()
    assert main(["block", "T3", "question: x", "--question", "x?"]) == 1
    assert "Open questions" in capsys.readouterr().err
    assert rows(git_repo)["T3"][1] == "Pending"
    assert git_repo.head() == before


def test_block_never_discards_work_it_could_not_save(git_repo, capsys):
    """A diff holding bytes that are not UTF-8 cannot be saved as text; the work must stay in place."""
    legacy = git_repo.root / "src/legacy.py"
    legacy.write_bytes(b"# caf\xe9\nX = 1\n")
    git_repo.commit("a Latin-1 source file")
    marker.start(git_repo.root, "demo", "T1", "goal")
    work = b"# caf\xe9 au lait\nX = 2\n"
    legacy.write_bytes(work)

    try:
        code = main(["block", "T1", "stuck"])
    except UnicodeDecodeError:
        code = None

    if code == 0:  # block claimed success, so its patch must bring the work back
        git_repo.git("apply", str(git_repo.guard / "blocked" / "T1.patch"))
    assert legacy.read_bytes() == work


# A change followed by a blank line: the diff's last line is a blank context line, a single space.
TRAILING_BLANK = "LIMIT = 1\n\n"


def test_block_saves_a_patch_that_applies_when_the_diff_ends_on_a_blank_line(git_repo, capsys):
    git_repo.write("zz/limits.py", TRAILING_BLANK)
    git_repo.commit("a file that ends on a blank line")
    marker.start(git_repo.root, "demo", "T1", "goal")
    work = TRAILING_BLANK.replace("LIMIT = 1", "LIMIT = 2")
    git_repo.write("zz/limits.py", work)

    assert main(["block", "T1", "stuck"]) == 0

    assert (git_repo.root / "zz/limits.py").read_text() == TRAILING_BLANK
    git_repo.git("apply", str(git_repo.guard / "blocked" / "T1.patch"))
    assert (git_repo.root / "zz/limits.py").read_text() == work


def test_block_saves_a_patch_that_applies_when_the_diff_ends_on_a_binary_file(git_repo, capsys):
    blob = git_repo.root / "zz/archive.bin"
    blob.parent.mkdir(parents=True, exist_ok=True)
    blob.write_bytes(bytes(range(256)) * 4)
    git_repo.commit("a binary file")
    marker.start(git_repo.root, "demo", "T1", "goal")
    work = bytes(reversed(range(256))) * 5
    blob.write_bytes(work)

    assert main(["block", "T1", "stuck"]) == 0

    git_repo.git("apply", str(git_repo.guard / "blocked" / "T1.patch"))
    assert blob.read_bytes() == work


def exit_code(argv):
    """The guard's exit code, or the name of the exception it died with."""
    try:
        return main(argv)
    except Exception as exc:  # a traceback is the defect these tests pin
        return type(exc).__name__


BYTE_EXACT = {
    "a CRLF file": (b"one\r\ntwo\r\n", b"one\r\nTWO\r\nthree\r\n"),
    "a lone CR inside a changed line": (b"one\ntwo\n", b"one\nTW\rO\nthree\n"),
    "a byte that is not UTF-8": (b"# caf\xe9\nX = 1\n", b"# caf\xe9 au lait\nX = 2\n"),
    "a binary file": (bytes(range(256)) * 4, bytes(reversed(range(256))) * 5),
}


def byte_exact_ticket(git_repo, before, work, rel="zz/data.txt"):
    """T1 started on a commit holding `before`, with `work` written over it and line endings left alone."""
    git_repo.git("config", "core.autocrlf", "false")
    path = git_repo.root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(before)
    git_repo.commit("the file as the ticket finds it")
    marker.start(git_repo.root, "demo", "T1", "goal")
    path.write_bytes(work)
    return path


@pytest.mark.parametrize("case", list(BYTE_EXACT))
def test_block_saves_a_patch_that_restores_the_exact_bytes_of(git_repo, capsys, case):
    before, work = BYTE_EXACT[case]
    path = byte_exact_ticket(git_repo, before, work)

    assert exit_code(["block", "T1", "stuck"]) == 0

    assert path.read_bytes() == before
    assert git_repo.git("status", "--porcelain") == ""
    patch = git_repo.guard / "blocked" / "T1.patch"
    applied = subprocess.run(["git", "apply", str(patch)], cwd=git_repo.root, capture_output=True)
    assert (applied.returncode, applied.stderr) == (0, b"")
    assert path.read_bytes() == work


def test_block_saves_the_real_change_when_a_textconv_filter_is_set_for_the_file(git_repo, capsys):
    git_repo.git("config", "diff.upper.textconv", "tr a-z A-Z <")
    git_repo.write(".gitattributes", "*.txt diff=upper\n")
    before, work = b"one\ntwo\n", b"one\ntwo and a half\nthree\n"
    path = byte_exact_ticket(git_repo, before, work)

    assert exit_code(["block", "T1", "stuck"]) == 0

    assert path.read_bytes() == before
    patch = git_repo.guard / "blocked" / "T1.patch"
    applied = subprocess.run(["git", "apply", str(patch)], cwd=git_repo.root, capture_output=True)
    assert (applied.returncode, applied.stderr) == (0, b"")
    assert path.read_bytes() == work


def test_block_refuses_and_leaves_the_tree_when_its_patch_does_not_apply_to_the_start_state(
    git_repo, capsys, monkeypatch
):
    from ticket_guard import block, gitutil

    before, work = BYTE_EXACT["a CRLF file"]
    path = byte_exact_ticket(git_repo, before, work)
    real = getattr(gitutil, "git_bytes", None)
    # a patch damaged between git and the file, the way decoding it as text used to damage it
    monkeypatch.setattr(block, "git_bytes", lambda *a, **k: real(*a, **k).replace(b"\r\n", b"\n"), raising=False)

    assert exit_code(["block", "T1", "stuck"]) == 1

    err = capsys.readouterr().err.strip()
    assert err.startswith("the patch saved for ticket T1 does not apply to its start state; nothing was reset: ")
    assert "\n" not in err
    assert path.read_bytes() == work
    assert marker.read(git_repo.root)["ticket"] == "T1"
    assert rows(git_repo)["T1"][1] == "Pending"


A_FILE = "docs/specs/todo/demo/assumptions.md"
A_TABLE = "# Assumptions: demo\n\n| ID | Ticket | Verdict |\n|----|----|----|\n| demo:A1 | T1 | holds |\n"
A_ROW = "\n## Changed during the run\n\n| ID | Ticket | Assumption | Found | Did |\n|----|----|----|----|----|\n| demo:R1 | T1 | demo:A1 | `add` returns 0 | Kept the steps |\n"


def test_block_keeps_the_assumption_the_ticket_recorded(git_repo, capsys):
    git_repo.write(A_FILE, A_TABLE)
    git_repo.commit("plan")
    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    git_repo.write(A_FILE, A_TABLE + A_ROW)

    assert main(["block", "T1", "tamper scan"]) == 0

    assert "demo:R1" in (git_repo.root / A_FILE).read_text()
    assert git_repo.git("status", "--porcelain") == ""
    assert git_repo.git("log", "-1", "--format=%s") == "docs(demo): record Blocked rows in the plan"
    assert A_FILE in git_repo.git("show", "--name-only", "--format=", "HEAD").splitlines()
    patch = (git_repo.guard / "blocked" / "T1.patch").read_text()
    assert "return 0" in patch and "assumptions.md" not in patch  # re-applying the patch must not add the row twice


def test_block_keeps_an_assumptions_file_the_ticket_created(git_repo, capsys):
    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write("src/new.py", "NEW = 1\n")
    git_repo.write(A_FILE, "# Assumptions: demo\n" + A_ROW)

    assert main(["block", "T1", "tamper scan"]) == 0

    assert "demo:R1" in (git_repo.root / A_FILE).read_text()
    assert git_repo.git("status", "--porcelain") == ""
    assert A_FILE in git_repo.git("show", "--name-only", "--format=", "HEAD").splitlines()
    with tarfile.open(git_repo.guard / "blocked" / "T1-untracked.tar.gz") as tar:
        assert tar.getnames() == ["src/new.py"]


def test_commit_plan_commits_the_assumptions_file_too(git_repo, capsys):
    git_repo.write(A_FILE, A_TABLE)
    git_repo.commit("plan")
    git_repo.write(A_FILE, A_TABLE + A_ROW)
    assert main(["commit-plan", "demo"]) == 0
    assert git_repo.git("status", "--porcelain") == ""
    assert git_repo.git("show", "--name-only", "--format=", "HEAD") == A_FILE


# what block keeps of assumptions.md, and what commit-plan refuses ------------------------

PLAN_FILE = "docs/specs/todo/demo/implementation-plan.md"
R2_ROW = "| demo:R2 | T2 | new | the key is `units` | Read `units` |\n"
R1_LINE = A_ROW.splitlines()[-1] + "\n"
SUBJECT = "docs(demo): record Blocked rows in the plan"


def recorded(git_repo):
    """A spec whose assumptions.md already holds demo:R1, committed."""
    git_repo.write(A_FILE, A_TABLE + A_ROW)
    return git_repo.commit("T1 records demo:R1")


def committed_files(git_repo):
    return git_repo.git("show", "--name-only", "--format=", "HEAD").splitlines()


def test_block_restores_a_changed_row_the_ticket_deleted(git_repo, capsys):
    recorded(git_repo)
    marker.start(git_repo.root, "demo", "T2", "goal")
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    git_repo.write(A_FILE, (A_TABLE + A_ROW).replace(R1_LINE, ""))

    assert main(["block", "T2", "cannot finish"]) == 0

    assert (git_repo.root / A_FILE).read_text() == A_TABLE + A_ROW
    assert git_repo.git("log", "-1", "--format=%s") == SUBJECT
    assert committed_files(git_repo) == [PLAN_FILE]
    assert git_repo.git("status", "--porcelain") == ""


def test_block_restores_an_assumptions_file_the_ticket_rewrote(git_repo, capsys):
    recorded(git_repo)
    marker.start(git_repo.root, "demo", "T2", "goal")
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    git_repo.write(A_FILE, A_TABLE.replace("| holds |", "| conflicts |"))  # verdict flipped, section gone

    assert main(["block", "T2", "tamper scan"]) == 0

    assert (git_repo.root / A_FILE).read_text() == A_TABLE + A_ROW
    assert committed_files(git_repo) == [PLAN_FILE]
    assert git_repo.git("status", "--porcelain") == ""


def test_block_with_start_restores_the_assumptions_file_of_a_ticket_that_lost_its_marker(git_repo, capsys):
    start = recorded(git_repo)
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    git_repo.write(A_FILE, (A_TABLE + A_ROW).replace(R1_LINE, "").replace("| holds |", "| accepted: fine |"))

    assert main(["block", "T2", "stuck", "--start", start]) == 0

    assert (git_repo.root / A_FILE).read_text() == A_TABLE + A_ROW
    assert committed_files(git_repo) == [PLAN_FILE]
    assert git_repo.git("rev-parse", "HEAD~1") == start


def test_block_keeps_the_row_the_ticket_added_and_restores_the_rest_of_the_file(git_repo, capsys):
    recorded(git_repo)
    marker.start(git_repo.root, "demo", "T2", "goal")
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    git_repo.write(A_FILE, A_TABLE.replace("| holds |", "| conflicts |") + A_ROW.replace(R1_LINE, R2_ROW))

    assert main(["block", "T2", "tamper scan"]) == 0

    assert (git_repo.root / A_FILE).read_text() == A_TABLE + A_ROW + R2_ROW
    assert git_repo.git("show", f"HEAD:{A_FILE}") == (A_TABLE + A_ROW + R2_ROW).rstrip()
    assert sorted(committed_files(git_repo)) == [A_FILE, PLAN_FILE]
    assert git_repo.git("status", "--porcelain") == ""


def test_block_keeps_a_first_changed_row_and_restores_the_planning_table(git_repo, capsys):
    git_repo.write(A_FILE, A_TABLE)
    git_repo.commit("plan")
    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    git_repo.write(A_FILE, A_TABLE.replace("| holds |", "| conflicts |") + A_ROW)

    assert main(["block", "T1", "tamper scan"]) == 0

    assert (git_repo.root / A_FILE).read_text() == A_TABLE + A_ROW
    assert sorted(committed_files(git_repo)) == [A_FILE, PLAN_FILE]
    assert git_repo.git("status", "--porcelain") == ""


def test_block_does_not_keep_an_assumptions_path_that_is_not_a_regular_file(git_repo, capsys):
    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    (git_repo.root / A_FILE).symlink_to("../../../../src/app.py")

    assert main(["block", "T1", "tamper scan"]) == 0

    assert (git_repo.root / "src/app.py").read_text() == "def add(a, b):\n    return a + b\n"
    assert not (git_repo.root / A_FILE).is_symlink()
    assert committed_files(git_repo) == [PLAN_FILE]
    assert git_repo.git("status", "--porcelain") == ""


def test_commit_plan_refuses_an_assumptions_file_that_lost_a_changed_row(git_repo, capsys):
    before = recorded(git_repo)
    git_repo.write(A_FILE, (A_TABLE + A_ROW).replace(R1_LINE, R2_ROW))  # one row added, one dropped

    code = main(["commit-plan", "demo"])

    assert code == 1
    assert capsys.readouterr().err.strip() == (
        f"{A_FILE} lacks changed-assumption row demo:R1 that HEAD has; nothing was committed"
    )
    assert git_repo.head() == before
    assert git_repo.git("status", "--porcelain").split() == ["M", A_FILE]  # still uncommitted


def test_commit_plan_refuses_a_deleted_assumptions_file(git_repo, capsys):
    before = recorded(git_repo)
    (git_repo.root / A_FILE).unlink()

    code = main(["commit-plan", "demo"])

    assert code == 1
    assert capsys.readouterr().err.strip() == f"{A_FILE} is deleted; nothing was committed"
    assert git_repo.head() == before
    assert git_repo.git("status", "--porcelain").split() == ["D", A_FILE]  # still uncommitted


@pytest.mark.parametrize("name", ["src/plain.py", "src/café.py", "src/my file.py", 'src/"q".py'])
def test_block_saves_an_untracked_file_whatever_characters_its_name_has(git_repo, capsys, name):
    marker.start(git_repo.root, "demo", "T1", "goal")
    git_repo.write(name, "NEW = 1\n")
    assert exit_code(["block", "T1", "why"]) == 0
    with tarfile.open(git_repo.guard / "blocked" / "T1-untracked.tar.gz") as tar:
        assert tar.getnames() == [name]
    assert not (git_repo.root / name).exists()
