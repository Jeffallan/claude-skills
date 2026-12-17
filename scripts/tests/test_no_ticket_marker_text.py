"""gr-3: no plugin file outside the guard names the ticket marker or the ticket-guard skill (AC12)."""

from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
# Allowed: spec:status's leftover-marker warning (gr-6), only in that file and only on a line naming the leftover
# marker; and the decision store's path, which keeps its name (owner decision 2), as a file or as the folder the
# goal launch denies edits to (owner decision 15).
STATUS = "plugin/commands/spec/status.md"
STORE = ("ticket-guard/decisions.jsonl", "ticket-guard/**")


def allowed(hit: str) -> bool:
    text = hit.split(":", 2)[2]
    if hit.startswith(f"{STATUS}:") and "leftover" in hit:
        return True
    return "ticket marker" not in text and text.count("ticket-guard") == sum(text.count(path) for path in STORE)


def test_no_ticket_marker_text_outside_the_guard() -> None:
    result = subprocess.run(
        [
            "git",
            "grep",
            "-nE",
            "ticket marker|ticket-guard",
            "--",
            "plugin",
            ":!plugin/runtime",
            ":!plugin/hooks",
            ":!plugin/skills/ticket-guard",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode in (0, 1), result.stderr  # git grep: 0 hits found, 1 none, other errors
    hits = [line for line in result.stdout.splitlines() if not allowed(line)]
    assert not hits, "ticket marker text outside the guard:\n" + "\n".join(hits)
