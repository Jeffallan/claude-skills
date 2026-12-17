"""The docs graders' gaps after review round 5: tool installs, the flagged docs branch and stale doc text (rubric-review-flow rv-8)."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
INSTALLS = (
    "github.com/lycheeverse/lychee",
    "npm install -g markdownlint-cli2@0.24.2",
    "npm install -g @mermaid-js/mermaid-cli@12.2.0",
    'npm exec --prefix "$(npm root -g)/@mermaid-js/mermaid-cli" -- puppeteer browsers install chrome-headless-shell',
)


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def section(text: str, heading: str) -> str:
    return text.split(heading + "\n")[1].split("\n#")[0]


def test_spec_review_doc_gives_the_docs_tool_installs():
    text = read("docs/workflow/spec-review.md")
    for install in INSTALLS:
        assert install in text, install


def test_workflow_commands_before_you_start_gives_the_docs_tool_installs():
    before = section(read("docs/WORKFLOW_COMMANDS.md"), "## Before you start")
    for install in INSTALLS:
        assert install in before, install


def test_review_docs_step_handles_a_flagged_docs_check():
    docs = section(read("plugin/commands/spec/review.md"), "### Docs, after a pass")
    branches = [ln for ln in docs.splitlines() if ln.startswith("- ") and "`flagged`" in ln]
    assert len(branches) == 1, branches
    branch = branches[0]
    assert "install hint" in branch
    assert "AskUserQuestion" in branch
    assert "Blocked table" in branch and "`rubric check --docs` as the gate" in branch


def test_goal_runs_doc_matches_step_5_and_the_final_report():
    para = next(p for p in read("docs/GOAL_RUNS.md").split("\n\n") if "review/result.md`'s Blocked table" in p)
    assert "accept or refine" not in para
    assert "passed" in para
    assert "Completion Status table" in para
    assert "lists it first" not in para


def test_features_doc_says_rubric_check_is_wired():
    text = read("docs/domain/features.md")
    assert "not wired" not in text
    para = next(p for p in text.split("\n\n") if "`rubric check` runs the gating checks" in p)
    for caller in ("spec:review", "spec:complete", "goal run"):
        assert caller in para, caller


def test_the_network_sentence_names_the_claude_process_run_batches_starts():
    for rel in ("plugin/README.md", "docs/architecture/external-integrations.md", "docs/intake-existing-docs.md"):
        line = next(ln for ln in read(rel).splitlines() if "reaches the network only through" in ln)
        # rubric's form in shipped text (gr-2); the intake docs follow when spec:review's doc writer updates them
        assert re.search(r"\b(rubric|guard) run-batches\b", line) and "Anthropic" in line, rel
