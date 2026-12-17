"""`rubric docs-check` matches `guard docs-check`: exit code, stdout, stderr, and a tree left as it was."""

from __future__ import annotations

from test_guard_docs import with_docs


def _run(main, args):
    try:
        code = main(args)
    except SystemExit as exc:  # argparse refusals
        code = exc.code
    return code


def test_rubric_docs_check_passes_consistent_docs(git_repo, capsys):
    from rubric.__main__ import main

    with_docs(git_repo)
    assert _run(main, ["docs-check"]) == 0
    assert capsys.readouterr().out == "docs consistent\n"


def _broken_related_and_citation(git_repo):
    with_docs(git_repo)
    git_repo.write(
        "docs/security/auth.md", "---\nrelated: [gone.md]\n---\n# Auth\n\n`src/app.py::nope` `src/x.py::f`\n"
    )


def test_docs_check_is_a_gating_check_rubric_check_runs(git_repo):
    from rubric import checks, result

    _broken_related_and_citation(git_repo)
    assert checks.docs_check in checks.DOCS
    record = checks.docs_check.fn(result.Context(git_repo.root, git_repo.head()), checks.docs_check)
    assert (record.status, record.gating) == ("failed", True)
    assert "security/auth.md: related doc gone.md does not exist" in record.items


# docsRoot and specsRoot are read as committed at HEAD in rubric's gate (review F89) -------------------------------


def test_an_uncommitted_docs_root_does_not_hide_a_committed_docs_problem_from_the_gate(git_repo, capsys):
    import json

    from rubric import checks, result
    from ticket_guard.__main__ import main as guard

    git_repo.write(".claude/workflow-config.json", "{}\n")
    git_repo.write("docs/a.md", "---\nrelated: [missing.md]\n---\n# A\n")
    git_repo.write("empty-dir/.keep", "")
    base = git_repo.commit("a doc with a missing related doc")
    git_repo.write(".claude/workflow-config.json", json.dumps({"docsRoot": "empty-dir"}))  # uncommitted
    (record,) = result.run_all(result.Context(git_repo.root, base, {}), [checks.docs_check])
    assert record.status == "failed", (record.reason, record.items)
    assert record.items == ["a.md: related doc missing.md does not exist"]
    capsys.readouterr()
    assert _run(guard, ["docs-check"]) == 0, "the guard's own docs-check still reads the working tree's config"


def test_an_uncommitted_specs_root_does_not_hide_a_committed_docs_problem_from_the_gate(git_repo):
    import json

    from rubric import checks, result

    git_repo.write(".claude/workflow-config.json", "{}\n")
    git_repo.write("docs/a.md", "---\nrelated: [missing.md]\n---\n# A\n")
    base = git_repo.commit("a doc with a missing related doc")
    git_repo.write(".claude/workflow-config.json", json.dumps({"specsRoot": "docs"}))  # uncommitted
    (record,) = result.run_all(result.Context(git_repo.root, base, {}), [checks.docs_check])
    assert record.status == "failed", (record.reason, record.items)
