#!/usr/bin/env bash
#
# Test that the review references match the bundled runtime: a row in the
# format references/review/rollup.md documents takes an owner decision through
# `rubric decide`, and `rubric decisions export --out` lists it.
#
# Usage: bash scripts/test-review-wiring.sh
# Exit codes: 0 = all tests pass, 1 = failure

set -euo pipefail

PASS=0
FAIL=0
pass() { PASS=$((PASS + 1)); echo "  PASS: $1"; }
fail() { FAIL=$((FAIL + 1)); echo "  FAIL: $1"; }
assert_equal() {
    if [ "$1" = "$2" ]; then pass "$3"; else fail "$3 (expected $2, got $1)"; fi
}
assert_contains() {
    if grep -qF -- "$2" "$1" 2>/dev/null; then pass "$3"; else fail "$3 ('$2' missing from $1)"; fi
}

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUBRIC=(env PYTHONPATH="$REPO_ROOT/runtime" python3 -m rubric)  # the source; the plugin ships it as plugin/runtime/rubric.pyz
VERIFIER="$REPO_ROOT/plugin/references/review/verifier.md"
ROLLUP_REF="$REPO_ROOT/plugin/references/review/rollup.md"

echo "review references"

# The verifier brief carries the rules the review rows rely on
for s in "debugging-wizard" "Reproduce, Isolate and Hypothesize" "one verifier per merged blocking or warning finding" \
    "acceptance criteria" "git worktree add --detach" "no gitignored files" "review/repro/" "unresolved" \
    "second look" "writes its own RED test" "refactor"; do
    assert_contains "$VERIFIER" "$s" "verifier brief covers '$s'"
done
for hidden in "reviewer" "tier" "reasoning"; do
    assert_contains "$VERIFIER" "Never in the packet" "verifier brief lists what the packet hides ($hidden)"
done
for s in "Tokens" "Minutes" "fixed-verified" "wontfix" "rejection-accepted" "rubric decide" "rubric decisions export"; do
    assert_contains "$ROLLUP_REF" "$s" "rollup reference covers '$s'"
done

# spec:review dispatches the plugin's reviewer and verifier agents
REVIEW="$REPO_ROOT/plugin/commands/spec/review.md"
for s in "fullstack-dev-skills:reviewer" "review/judgment-code.md" "references/review/judgment.md"; do
    assert_contains "$REVIEW" "$s" "spec:review names '$s'"
done
assert_contains "$VERIFIER" "fullstack-dev-skills:verifier" "verifier brief runs in the verifier agent"

echo "runtime wiring"

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
git -C "$WORK" init -q
git -C "$WORK" config user.email test@example.com
git -C "$WORK" config user.name test
SPEC="$WORK/docs/specs/todo/demo"
mkdir -p "$SPEC/review"
printf '# Demo\n\n**Spec:** demo\n\n## Readiness\n\n| Ticket | Readiness | Evidence or question |\n|---|---|---|\n| T1 | Ready | - |\n' >"$SPEC/overview.md"
printf '# Demo plan\n\n## Completion Status\n\n| Ticket | Status | Completed Date | Notes |\n|---|---|---|---|\n| T1 | Done | 2026-11-10 | - |\n' >"$SPEC/implementation-plan.md"
git -C "$WORK" add -A
git -C "$WORK" commit -qm init

# A PR-feedback row in the documented format takes the owner's answer, and the export lists it
printf '# PR feedback, round 1\n\n| ID | Tier | Suggested | Sources | Location | Claim | Verdict | Proof | Evidence | Reason | Tokens | Minutes | Status |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|\n| P1 | advisory | - | reviewer | src/a.py:1 | Why this name? | - | - | - | - | - | - | open |\n' >"$SPEC/review/pr-feedback-1.md"
set +e
(cd "$WORK" && "${RUBRIC[@]}" decide P1 answered --spec demo --session test >/dev/null 2>&1)
rc=$?
set -e
assert_equal "$rc" "0" "rubric decide records an answer on a documented PR-feedback row"
(cd "$WORK" && "${RUBRIC[@]}" decisions export demo --out "$WORK/prior.jsonl" >/dev/null)
assert_contains "$WORK/prior.jsonl" '"row": "P1"' "the export lists the decision"
assert_contains "$WORK/prior.jsonl" '"status": "answered"' "the export keeps its status"
set +e
(cd "$WORK" && "${RUBRIC[@]}" decide P9 answered --spec demo --session test >/dev/null 2>&1)
rc=$?
set -e
assert_equal "$rc" "1" "rubric decide refuses an id the spec does not hold"

echo ""
echo "Results: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
