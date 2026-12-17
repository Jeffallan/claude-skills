"""rv-22: `guard run-batches` starts one fresh `claude -p` process per batch, never /compact or --resume."""

from tests.test_guard_batches import calls, fake_claude, goal_prompt, statuses


def _run(git_repo, tmp_path, monkeypatch, *args):
    from ticket_guard.__main__ import main

    goal_prompt(git_repo)
    claude, log = fake_claude(tmp_path, monkeypatch)
    assert main(["run-batches", "demo", *args, "--claude", claude]) == 0
    return calls(log)


def test_no_call_compacts_or_resumes(git_repo, capsys, tmp_path, monkeypatch):
    seen = _run(git_repo, tmp_path, monkeypatch, "--batch-size", "1")
    assert all("/compact" not in c and "--resume" not in c for c in seen)


def test_each_batch_is_exactly_one_fresh_process(git_repo, capsys, tmp_path, monkeypatch):
    seen = _run(git_repo, tmp_path, monkeypatch, "--batch-size", "2")
    prompts = [c[c.index("-p") + 1] for c in seen]
    assert len(seen) == 2
    assert "tickets T1, T2)" in prompts[0] and "tickets T3)" in prompts[1]
    assert seen[0][2:] == seen[1][2:]  # same flags, nothing carried over from the first batch
    assert statuses(git_repo) == {"T1": "Done", "T2": "Done", "T3": "Done"}
