"""The docs grader's findings after review round 8 (rubric-review-flow rv-13)."""

from test_review_rv8_text import read, section

BARE_BROWSER = "npx puppeteer browsers install chrome-headless-shell"
MMDC_BROWSER = (
    'npm exec --prefix "$(npm root -g)/@mermaid-js/mermaid-cli" -- puppeteer browsers install chrome-headless-shell'
)


def row(text: str, key: str) -> str:
    return next(ln for ln in text.splitlines() if ln.startswith(f"| `{key}` |"))


def test_docs_install_the_browser_mmdcs_own_puppeteer_needs():
    for rel in ("docs/WORKFLOW_COMMANDS.md", "docs/workflow/spec-review.md"):
        text = read(rel)
        assert BARE_BROWSER not in text, rel
        assert MMDC_BROWSER in text, rel


def test_tracker_setup_verify_row_says_once_per_ticket():
    verify = row(read("docs/TRACKER_SETUP.md"), "verify")
    assert "at least twice" not in verify
    assert "once per ticket" in verify and "ticket:complete" in verify


def test_tracker_setup_docs_root_row_names_the_review_doc_writer():
    docs_root = row(read("docs/TRACKER_SETUP.md"), "docsRoot")
    assert "tickets must keep" not in docs_root
    assert "spec:review" in docs_root


def test_tracker_setup_names_the_review_checks_that_catch_a_changed_test():
    para = next(p for p in read("docs/TRACKER_SETUP.md").split("\n\n") if p.startswith("That catches files"))
    assert "tampering" not in para
    assert "`red`" in para and "`tests-removed`" in para


def test_tracker_setup_and_before_you_start_name_the_rubric_keys():
    texts = {
        "docs/TRACKER_SETUP.md": read("docs/TRACKER_SETUP.md"),
        "Before you start": section(read("docs/WORKFLOW_COMMANDS.md"), "## Before you start"),
    }
    for where, text in texts.items():
        for key in ("`rubric.test`", "`rubric.coverageCommand`", "`rubric.testNamed`"):
            assert key in text, (where, key)
        assert "operations/configuration.md" in text, where
        assert "`flagged`" in text and "never `passed`" in text, where
    assert row(texts["docs/TRACKER_SETUP.md"], "rubric.test")


def test_configuration_lists_the_rubric_block_this_repo_sets():
    line = next(ln for ln in read("docs/operations/configuration.md").splitlines() if "This repository has one" in ln)
    assert "`rubric`" in line.split("This repository has one")[1]


def test_ticket_complete_doc_says_an_attended_failed_check_stops():
    text = read("docs/workflow/ticket-complete.md")
    step = next(ln for ln in text.splitlines() if ln.startswith("2. **Checks.**"))
    assert "Attended" in step and "stops" in step


def test_features_says_spec_complete_reruns_only_when_code_changed():
    para = next(
        p for p in read("docs/domain/features.md").split("\n\n") if "`rubric check` runs the gating checks" in p
    )
    assert "reruns it before the PR" not in para
    assert "only when code changed" in para


def test_manifest_has_no_stale_review_or_complete_mentions():
    text = read("plugin/commands/workflow-manifest.yaml")
    assert "blind verifiers" not in text
    assert "docs:verify" not in text
