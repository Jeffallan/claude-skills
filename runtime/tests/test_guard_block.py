import tarfile

from conftest import assert_saved_patch_restores, commit_plan
import pytest
from rubric import plan
from rubric.__main__ import main


def rows(git_repo):
    return plan.status_rows(git_repo.root / "docs/specs/todo/demo/implementation-plan.md")


def questions(git_repo):
    lines = (git_repo.root / "docs/specs/todo/demo/implementation-plan.md").read_text().splitlines()
    return plan.question_rows(lines)


def test_block_never_discards_work_it_could_not_save(git_repo, capsys):
    """A diff holding bytes that are not UTF-8 cannot be saved as text; the work must stay in place."""
    legacy = git_repo.root / "src/legacy.py"
    legacy.write_bytes(b"# caf\xe9\nX = 1\n")
    git_repo.commit("a Latin-1 source file")
    work = b"# caf\xe9 au lait\nX = 2\n"
    legacy.write_bytes(work)

    try:
        code = main(["block", "T1", "stuck"])
    except UnicodeDecodeError:
        code = None

    if code == 0:  # block claimed success, so its patch must bring the work back
        git_repo.git("apply", str(git_repo.guard.parent / "rubric" / "blocked" / "T1.patch"))
    assert legacy.read_bytes() == work


# A change followed by a blank line: the diff's last line is a blank context line, a single space.
TRAILING_BLANK = "LIMIT = 1\n\n"


def test_block_saves_a_patch_that_applies_when_the_diff_ends_on_a_blank_line(git_repo, capsys):
    git_repo.write("zz/limits.py", TRAILING_BLANK)
    git_repo.commit("a file that ends on a blank line")
    work = TRAILING_BLANK.replace("LIMIT = 1", "LIMIT = 2")
    git_repo.write("zz/limits.py", work)

    assert main(["block", "T1", "stuck"]) == 0

    assert (git_repo.root / "zz/limits.py").read_text() == TRAILING_BLANK
    git_repo.git("apply", str(git_repo.guard.parent / "rubric" / "blocked" / "T1.patch"))
    assert (git_repo.root / "zz/limits.py").read_text() == work


def test_block_saves_a_patch_that_applies_when_the_diff_ends_on_a_binary_file(git_repo, capsys):
    blob = git_repo.root / "zz/archive.bin"
    blob.parent.mkdir(parents=True, exist_ok=True)
    blob.write_bytes(bytes(range(256)) * 4)
    git_repo.commit("a binary file")
    work = bytes(reversed(range(256))) * 5
    blob.write_bytes(work)

    assert main(["block", "T1", "stuck"]) == 0

    git_repo.git("apply", str(git_repo.guard.parent / "rubric" / "blocked" / "T1.patch"))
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
    path.write_bytes(work)
    return path


def test_block_saves_the_real_change_when_a_textconv_filter_is_set_for_the_file(git_repo, capsys):
    git_repo.git("config", "diff.upper.textconv", "tr a-z A-Z <")
    git_repo.write(".gitattributes", "*.txt diff=upper\n")
    before, work = b"one\ntwo\n", b"one\ntwo and a half\nthree\n"
    path = byte_exact_ticket(git_repo, before, work)

    assert exit_code(["block", "T1", "stuck"]) == 0

    assert path.read_bytes() == before
    assert_saved_patch_restores(git_repo, path, work)


A_FILE = "docs/specs/todo/demo/assumptions.md"
A_TABLE = "# Assumptions: demo\n\n| ID | Ticket | Verdict |\n|----|----|----|\n| demo:A1 | T1 | holds |\n"
A_ROW = "\n## Changed during the run\n\n| ID | Ticket | Assumption | Found | Did |\n|----|----|----|----|----|\n| demo:R1 | T1 | demo:A1 | `add` returns 0 | Kept the steps |\n"


def test_block_keeps_the_assumption_the_ticket_recorded(git_repo, capsys):
    git_repo.write(A_FILE, A_TABLE)
    git_repo.commit("plan")
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    git_repo.write(A_FILE, A_TABLE + A_ROW)

    assert main(["block", "T1", "tamper scan"]) == 0

    assert "demo:R1" in (git_repo.root / A_FILE).read_text()
    assert git_repo.git("status", "--porcelain") == ""
    assert git_repo.git("log", "-1", "--format=%s") == "docs(demo): record Blocked rows in the plan"
    assert A_FILE in git_repo.git("show", "--name-only", "--format=", "HEAD").splitlines()
    patch = (git_repo.guard.parent / "rubric" / "blocked" / "T1.patch").read_text()
    assert "return 0" in patch and "assumptions.md" not in patch  # re-applying the patch must not add the row twice


def test_block_keeps_an_assumptions_file_the_ticket_created(git_repo, capsys):
    git_repo.write("src/new.py", "NEW = 1\n")
    git_repo.write(A_FILE, "# Assumptions: demo\n" + A_ROW)

    assert main(["block", "T1", "tamper scan"]) == 0

    assert "demo:R1" in (git_repo.root / A_FILE).read_text()
    assert git_repo.git("status", "--porcelain") == ""
    assert A_FILE in git_repo.git("show", "--name-only", "--format=", "HEAD").splitlines()
    with tarfile.open(git_repo.guard.parent / "rubric" / "blocked" / "T1-untracked.tar.gz") as tar:
        assert tar.getnames() == ["src/new.py"]


def test_commit_plan_commits_the_assumptions_file_too(git_repo, capsys):
    git_repo.write(A_FILE, A_TABLE)
    git_repo.commit("plan")
    git_repo.write(A_FILE, A_TABLE + A_ROW)
    assert commit_plan("demo") == 0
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
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    git_repo.write(A_FILE, (A_TABLE + A_ROW).replace(R1_LINE, ""))

    assert main(["block", "T2", "cannot finish"]) == 0

    assert (git_repo.root / A_FILE).read_text() == A_TABLE + A_ROW
    assert git_repo.git("log", "-1", "--format=%s") == SUBJECT
    assert committed_files(git_repo) == [PLAN_FILE]
    assert git_repo.git("status", "--porcelain") == ""


def test_block_restores_an_assumptions_file_the_ticket_rewrote(git_repo, capsys):
    recorded(git_repo)
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    git_repo.write(A_FILE, A_TABLE.replace("| holds |", "| conflicts |"))  # verdict flipped, section gone

    assert main(["block", "T2", "tamper scan"]) == 0

    assert (git_repo.root / A_FILE).read_text() == A_TABLE + A_ROW
    assert committed_files(git_repo) == [PLAN_FILE]
    assert git_repo.git("status", "--porcelain") == ""


def test_block_saves_the_assumptions_file_it_restores_beside_the_patch(git_repo, capsys):
    recorded(git_repo)
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    working = A_TABLE.replace("| holds |", "| conflicts |")  # verdict flipped, section gone
    git_repo.write(A_FILE, working)

    assert main(["block", "T2", "tamper scan"]) == 0

    copy = git_repo.root / ".git" / "rubric" / "blocked" / "T2-assumptions.md"
    assert copy.is_file()
    assert copy.read_text() == working
    saved = [line for line in capsys.readouterr().out.splitlines() if line.startswith("saved: ")]
    assert len(saved) == 1 and str(copy) in saved[0]
    assert (git_repo.root / A_FILE).read_text() == A_TABLE + A_ROW


def test_commit_plan_refuses_an_assumptions_file_whose_planning_row_changed(git_repo, capsys):
    from rubric import plan
    from rubric.errors import GuardError

    before = recorded(git_repo)
    flipped = (A_TABLE + A_ROW).replace("| holds |", "| conflicts |")
    git_repo.write(A_FILE, flipped)

    with pytest.raises(GuardError, match="demo:A1"):
        plan.commit(git_repo.root, "demo")

    assert git_repo.head() == before
    assert git_repo.git("status", "--porcelain") == f"M {A_FILE}"
    assert (git_repo.root / A_FILE).read_text() == flipped


def test_block_keeps_the_row_the_ticket_added_and_restores_the_rest_of_the_file(git_repo, capsys):
    recorded(git_repo)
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
    git_repo.write("src/app.py", "def add(a, b):\n    return 0\n")
    git_repo.write(A_FILE, A_TABLE.replace("| holds |", "| conflicts |") + A_ROW)

    assert main(["block", "T1", "tamper scan"]) == 0

    assert (git_repo.root / A_FILE).read_text() == A_TABLE + A_ROW
    assert sorted(committed_files(git_repo)) == [A_FILE, PLAN_FILE]
    assert git_repo.git("status", "--porcelain") == ""


def test_block_does_not_keep_an_assumptions_path_that_is_not_a_regular_file(git_repo, capsys):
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

    code = commit_plan("demo")

    assert code == 1
    assert capsys.readouterr().err.strip() == (
        f"{A_FILE} lacks changed-assumption row demo:R1 that HEAD has; nothing was committed"
    )
    assert git_repo.head() == before
    assert git_repo.git("status", "--porcelain").split() == ["M", A_FILE]  # still uncommitted


def test_commit_plan_refuses_a_deleted_assumptions_file(git_repo, capsys):
    before = recorded(git_repo)
    (git_repo.root / A_FILE).unlink()

    code = commit_plan("demo")

    assert code == 1
    assert capsys.readouterr().err.strip() == f"{A_FILE} is deleted; nothing was committed"
    assert git_repo.head() == before
    assert git_repo.git("status", "--porcelain").split() == ["D", A_FILE]  # still uncommitted


@pytest.mark.parametrize("name", ["src/plain.py", "src/café.py", "src/my file.py", 'src/"q".py'])
def test_block_saves_an_untracked_file_whatever_characters_its_name_has(git_repo, capsys, name):
    git_repo.write(name, "NEW = 1\n")
    assert exit_code(["block", "T1", "why"]) == 0
    with tarfile.open(git_repo.guard.parent / "rubric" / "blocked" / "T1-untracked.tar.gz") as tar:
        assert tar.getnames() == [name]
    assert not (git_repo.root / name).exists()
