"""Checks over the repository itself, importable so the eval scorers reuse them instead of copying them."""

from __future__ import annotations

from rubric import api, coverage, docgate, docs, junit, lint, red, security, shuffle, structure, tickets
from rubric.result import CHECKS, FAILED, PASSED, Check, Context, Result


def _docs_check(ctx: Context, check: Check) -> Result:
    problems = docs.check(ctx.cwd, "HEAD")  # a gate: an uncommitted docsRoot or specsRoot must not move what it reads
    if problems:
        return check.result(FAILED, f"{len(problems)} doc problem(s)", "rubric docs-check", 1, problems)
    return check.result(PASSED, "docs consistent", "rubric docs-check", 0)


docs_check = Check("docs-check", True, _docs_check)

# The order `rubric check` runs them in: cheap first. Every check runs, so one fix round sees every failure.
CHECKS[:] = [
    tickets.status,
    tickets.outside,
    tickets.notes,
    structure.complexity,
    structure.duplication,
    api.api,
    security.secrets,
    security.static,
    security.warnings,
    security.deps,
    lint.lint,
    lint.layers,
    junit.suite,
    junit.removed,
    red.red,
    coverage.changed,
    coverage.overall,
    shuffle.shuffled,
]

# `rubric check --docs`: the doc checks, gating first, then the two that are only shown.
DOCS = [
    docs_check,
    docgate.links,
    docgate.lint,
    docgate.removed,
    docgate.user_names,
    docgate.external,
    docgate.duplication,
    docgate.mermaid,
]
