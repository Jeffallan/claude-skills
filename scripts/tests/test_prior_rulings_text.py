"""spec:review shows prior owner rulings flag-only, without overwriting the committed file (gr-7, AC21)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_review_shows_prior_rulings_flag_only() -> None:
    text = (ROOT / "plugin/commands/spec/review.md").read_text(encoding="utf-8")
    para = next(p for p in text.split("\n\n") if p.startswith("**Prior rulings.**"))
    assert "rubric decisions export <spec-name> --out" in para
    assert "review/decisions.jsonl" in para
    assert "flag-only" in para
    assert "guard decisions" not in para
    assert "leaves the committed file as it is" in para  # never overwrites the committed file
    assert "only the Accept step in Step 5 exports over it" in para
