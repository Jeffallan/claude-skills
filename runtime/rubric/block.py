"""Save a blocked ticket's work, check the save applies, and restore the tree."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
import tarfile
import tempfile
from typing import Any

from rubric import plan
from rubric.errors import GuardError
from rubric.gitutil import WORK_DIFF, git, git_bytes, git_dir, git_paths, require_path_segment, top


def save_and_restore(
    cwd: Path, ticket: str, start_sha: str, plan_file: Path, out: Path, git_bytes: Callable[..., bytes] = git_bytes
) -> dict[str, Any]:
    """Save the work since `start_sha` under `out` (a patch, and a tarball of untracked files), prove the patch applies,
    reset to `start_sha`, then write back the plan and the rows the ticket added to assumptions.md. When that drops
    other edits to assumptions.md, the ticket's copy is saved first, as `<ticket>-assumptions.md` under `out`."""
    require_path_segment(ticket, "ticket")
    root = top(cwd)
    # The plan and the spec's assumptions.md outlive the restore: a `Changed during the run` row is for the owner whatever stopped the ticket
    changed = plan_file.with_name("assumptions.md")
    # A symlink there is the ticket's work like any other: writing it back would write through it after the reset.
    kept = [plan_file] if changed.is_symlink() else [plan_file, changed]
    rels = [p.relative_to(root).as_posix() for p in kept]
    out.mkdir(parents=True, exist_ok=True)
    patch = out / f"{ticket}.patch"
    diff = git_bytes(cwd, *WORK_DIFF, start_sha, "--", ".", *(f":(exclude){r}" for r in rels))
    if diff or not (patch.is_file() and patch.stat().st_size):  # a retry has nothing left: keep the earlier save
        patch.write_bytes(diff)
    if diff:  # prove the file on a throwaway index before the reset destroys the only other copy
        with tempfile.TemporaryDirectory() as tmp:
            env = {"GIT_INDEX_FILE": str(Path(tmp) / "index")}
            try:
                git_bytes(root, "read-tree", start_sha, env=env)
                git_bytes(root, "apply", "--check", "--cached", str(patch), env=env)
            except GuardError as exc:
                why = str(exc).split(" failed: ", 1)[-1]
                raise GuardError(
                    f"the patch saved for ticket {ticket} does not apply to its start state; nothing was reset: {why}"
                ) from exc
    untracked = [p for p in git_paths(cwd, "ls-files", "--others", "--exclude-standard") if p not in rels]
    tarball = None
    if untracked:
        tarball = out / f"{ticket}-untracked.tar.gz"
        with tarfile.open(tarball, "w:gz") as tar:
            for rel in untracked:
                tar.add(root / rel, arcname=rel)
    texts = {p: p.read_text(encoding="utf-8") for p in kept if p.is_file()}
    git(cwd, "reset", "-q", "--hard", start_sha)
    for rel in untracked:
        (root / rel).unlink(missing_ok=True)
    copy = out / f"{ticket}-assumptions.md"
    for path, text in texts.items():
        if path == changed and git(cwd, "ls-tree", start_sha, "--", rels[-1]):
            # Only the rows the ticket added outlive it: a deleted row or a rewritten table is restored.
            restored = plan.keep_added_rows(path.read_text(encoding="utf-8"), text)
            if restored != text:  # a retry that drops nothing keeps the earlier copy, as the patch does
                copy.write_text(text, encoding="utf-8")
            text = restored
        path.write_text(text, encoding="utf-8")
    return {
        "patch": str(patch),
        "untracked": str(tarball) if tarball else None,
        "assumptions": str(copy) if copy.is_file() else None,
        "files": untracked,
    }


def block(
    cwd: Path, ticket: str, reason: str, spec: str | None = None, start: str | None = None, question: str | None = None
) -> dict[str, Any]:
    """Save the ticket's work under .git/rubric/blocked/, reset to `start` (default HEAD), write the Blocked row (and
    an Open question) and commit the plan. Every refusal comes before anything changes."""
    require_path_segment(ticket, "ticket")
    if spec is not None:
        require_path_segment(spec, "spec")
    cwd = top(cwd)  # the reset can delete the folder the command was run from
    head = git(cwd, "rev-parse", "HEAD")
    if start is not None and git(cwd, "rev-parse", start) != head:
        raise GuardError(f"HEAD has moved past the start SHA {start[:12]}; nothing was changed")
    spec = spec or plan.find_spec(cwd, ticket)
    plan_file = plan.plan_path(cwd, spec)
    if ticket not in plan.status_rows(plan_file):
        raise GuardError(f"ticket {ticket} has no row in the Completion Status table of {plan_file}")
    if question:
        plan.questions_table(plan_file)
    found = git_dir(cwd)
    assert found is not None  # top() above proved this is a repository
    # git_bytes is looked up here at call time, so a test can damage the saved patch through this module
    saved = save_and_restore(cwd, ticket, head, plan_file, found / "rubric" / "blocked", git_bytes=git_bytes)
    plan.set_status(plan_file, ticket, plan.BLOCKED, reason)
    if question:
        plan.add_question(plan_file, ticket, " ".join(question.split()), "rubric block")
    try:
        committed = plan.commit(cwd, spec)
    except GuardError as exc:
        kept = ", ".join(p for p in (saved["patch"], saved["untracked"], saved["assumptions"]) if p)
        raise GuardError(
            f"{exc}\nthe work was saved to {kept} and the tree was reset to {head[:12]}; the Blocked row for {ticket}"
            f" is written and staged in {plan_file.relative_to(cwd).as_posix()}: commit it once the cause is fixed"
        ) from exc
    return saved | {"spec": spec, "committed": committed}
