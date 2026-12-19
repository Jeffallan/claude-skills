#!/usr/bin/env bash
#
# Test the plugin tree under plugin/, which the marketplace entry ships
# ("source": "./plugin").
#
# Usage: bash scripts/test-plugin-tree.sh
# Exit codes: 0 = all tests pass, 1 = failure

set -euo pipefail

PASS=0
FAIL=0
CLEANUP_DIRS=()

cleanup() {
    for dir in "${CLEANUP_DIRS[@]}"; do
        rm -rf "$dir"
    done
}
trap cleanup EXIT

# Helpers
pass() { PASS=$((PASS + 1)); echo "  PASS: $1"; }
fail() { FAIL=$((FAIL + 1)); echo "  FAIL: $1"; }

assert_exists() {
    if [ -e "$1" ]; then pass "$2"; else fail "$2 (missing)"; fi
}

assert_not_exists() {
    if [ ! -e "$1" ]; then pass "$2"; else fail "$2 (should not be shipped)"; fi
}

assert_exit_zero() {
    if [ "$1" -eq 0 ]; then pass "$2"; else fail "$2 (expected exit 0, got $1)"; fi
}

assert_equal() {
    if [ "$1" = "$2" ]; then pass "$3"; else fail "$3 (expected $2, got $1)"; fi
}

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$REPO_ROOT/plugin"

echo "plugin tree"

assert_equal "$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['plugins'][0]['source'])" "$REPO_ROOT/.claude-plugin/marketplace.json" 2>/dev/null)" "./plugin" "the marketplace entry ships ./plugin"

# Shipped content
assert_exists "$OUT/.claude-plugin/plugin.json" "ships plugin.json"
assert_exists "$OUT/runtime/schemas/tickets.v1.json" "ships runtime/schemas/tickets.v1.json"
assert_exists "$OUT/runtime/schemas/next.v1.json" "ships runtime/schemas/next.v1.json"
assert_exists "$OUT/skills" "ships skills/"
assert_exists "$OUT/commands" "ships commands/"
assert_exists "$OUT/references/common-ground" "ships references/common-ground/"
# Claude Code names a command after its path, so this registers as /fullstack-dev-skills:common-ground
assert_exists "$OUT/commands/common-ground.md" "ships commands/common-ground.md"
assert_equal "$(find "$OUT/commands" -name 'COMMAND.md' | wc -l | tr -d ' ')" "0" "ships no commands named COMMAND"
assert_exists "$OUT/references/adapters/operations.md" "ships references/adapters/"
assert_exists "$OUT/references/specs/launch.md" "ships references/specs/"
assert_exists "$OUT/references/review/verifier.md" "ships references/review/"

# The ticket guard's companion skill and its hooks went with the guard (v0.6.0), and its guard.pyz shim after it
assert_not_exists "$OUT/skills/ticket-guard" "ships no ticket-guard skill"
assert_not_exists "$OUT/hooks" "ships no hooks"
assert_not_exists "$OUT/runtime/guard.pyz" "ships no guard shim"
assert_not_exists "$OUT/runtime/tests" "excludes the runtime tests"

# rubric ships the same way: one runnable file, no source tree
assert_exists "$OUT/runtime/rubric.pyz" "ships the bundled rubric"
assert_not_exists "$OUT/runtime/rubric" "excludes the rubric source tree"
set +e
rubric_help=$(python3 "$OUT/runtime/rubric.pyz" --help 2>&1)
rc=$?
set -e
assert_exit_zero "$rc" "rubric.pyz runs --help"
if <<<"$rubric_help" grep -q "usage: rubric"; then pass "rubric.pyz prints its usage"; else fail "rubric.pyz prints its usage"; fi

assert_exists "$OUT/LICENSE" "ships LICENSE"

# The phase checks run the suite, through rubric cached; the main session no longer runs it at phase boundaries
if grep -q "Full suite at phase boundaries" "$OUT/commands/intake.md"; then fail "intake no longer runs the full suite at phase boundaries"; else pass "intake no longer runs the full suite at phase boundaries"; fi

# Parallel testing writers: each procedure says how it reports tracker edits in a batch; agents know the item report
for p in testing-features testing-authorization testing-owasp testing-user-flows; do
    if grep -q "Parallel testing writers" "$OUT/references/intake/procedures/$p.md"; then pass "$p explains its batch tracker edits"; else fail "$p explains its batch tracker edits"; fi
done
for a in doc-writer test-writer security-prober architect; do
    if grep -q "item report" "$OUT/agents/$a.md"; then pass "agent $a ends with the item report"; else fail "agent $a ends with the item report"; fi
done

# The assumptions loop: spec:current, spec:diff and common-ground, with the ground file in the repo
for c in current diff; do assert_exists "$OUT/commands/spec/$c.md" "ships spec:$c"; done
assert_exists "$OUT/references/specs/assumptions.md" "ships the shared assumptions reference"
MENU="common-ground discovery:approve discovery:create intake spec:complete spec:create spec:current spec:diff spec:review spec:status spec:triage ticket:complete ticket:execute"
assert_equal "$(python3 -c "import json,sys; print(' '.join(sorted(json.load(open(sys.argv[1]))['commands'])))" "$OUT/.claude-plugin/plugin.json" 2>/dev/null)" "$MENU" "plugin.json maps exactly the 13 menu commands"
assert_equal "$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['workflowCount'])" "$REPO_ROOT/version.json" 2>/dev/null)" "13" "version.json counts all 13 commands, intake and common-ground included"
if grep -qF "plus \`intake\` and \`common-ground\`" "$REPO_ROOT/QUICKSTART.md"; then fail "QUICKSTART's command count already includes intake and common-ground"; else pass "QUICKSTART's command count already includes intake and common-ground"; fi
CG="$OUT/commands/common-ground.md"
if grep -q 'argument-hint: "\[--list\] \[--check\] \[--graph\] \[spec ...\]"' "$CG"; then pass "common-ground takes spec names"; else fail "common-ground takes spec names"; fi
if grep -rqE "~/.claude/common-ground/\{project" "$CG" "$OUT/references/common-ground" "$OUT/commands/common-ground.yaml"; then fail "the ground file lives in the repo"; else pass "the ground file lives in the repo"; fi
for f in "$CG" "$OUT/commands/spec/diff.md"; do
    if grep -q "references/specs/assumptions.md" "$f" 2>/dev/null; then pass "$(basename "$f") lists assumptions through the shared reference"; else fail "$(basename "$f") lists assumptions through the shared reference"; fi
done
if grep -q "rubric.pyz\" current-state\|rubric current-state" "$OUT/commands/spec/current.md" 2>/dev/null; then pass "spec:current compiles the current state"; else fail "spec:current compiles the current state"; fi
if grep -q -- "--roadmap" "$OUT/references/intake/procedures/create-system-description.md"; then fail "create-system-description drops --roadmap"; else pass "create-system-description drops --roadmap"; fi

# common-ground in planning: a gate in spec:create, advisory in spec:triage, counts from rubric tally
SC="$OUT/commands/spec/create.md"; ST="$OUT/commands/spec/triage.md"; AR="$OUT/references/specs/assumptions.md"
if grep -q "current-state --check" "$SC" && grep -q "rubric tally" "$SC" && grep -q "assumptions.md" "$SC"; then pass "spec:create gates on the assumptions check"; else fail "spec:create gates on the assumptions check"; fi
if grep -q "state is wrong: spec:current" "$SC" && grep -q "table holds tickets only" "$SC"; then pass "spec:create settles conflicts on ticket rows"; else fail "spec:create settles conflicts on ticket rows"; fi
if grep -q "current-state --check" "$ST" && grep -q "rubric tally" "$ST" && grep -q "never stops for it" "$ST"; then pass "spec:triage runs the assumptions check as advisory"; else fail "spec:triage runs the assumptions check as advisory"; fi
if grep -q "rubric tally" "$CG" && grep -q "current-state --check" "$CG"; then pass "common-ground quotes its counts from rubric tally"; else fail "common-ground quotes its counts from rubric tally"; fi
if grep -q -- '--sequence "<spec-name>:A" --count <n>' "$SC" && grep -q -- '--sequence "<spec-name>:A" --count <n>' "$AR"; then pass "spec:create passes the number of rows it listed to rubric tally"; else fail "spec:create passes the number of rows it listed to rubric tally"; fi
if grep -q "## The spec's assumptions file" "$AR" && grep -q "## The check" "$AR"; then pass "the assumptions reference defines the spec's file and the check"; else fail "the assumptions reference defines the spec's file and the check"; fi
if grep -q "COMMON-GROUND.md\|ground.index.json" "$SC" "$ST"; then fail "planning never writes the shared ground file"; else pass "planning never writes the shared ground file"; fi

# a goal run records an assumption it changed; spec:review rules on it through rubric decide
TE="$OUT/commands/ticket/execute.md"; TC="$OUT/commands/ticket/complete.md"; SR="$OUT/commands/spec/review.md"
if grep -q "Changed during the run" "$TE" && grep -q "assumptions.md" "$TC"; then pass "the ticket commands record and commit a changed assumption"; else fail "the ticket commands record and commit a changed assumption"; fi
if grep -q "Changed during the run" "$SR" && grep -q "rubric decide <R-id> accepted" "$SR"; then pass "spec:review rules on changed assumptions through rubric decide"; else fail "spec:review rules on changed assumptions through rubric decide"; fi
if grep -q "## Changed during the run" "$AR" && grep -q "Changed during the run" "$OUT/references/specs/templates/goal-prompt.md" && grep -q "wrong assumption" "$OUT/references/specs/unattended.md"; then pass "the references and the goal prompt carry the changed-assumption rule"; else fail "the references and the goal prompt carry the changed-assumption rule"; fi

# discovery:approve absorbs discovery:synthesize
assert_not_exists "$OUT/commands/discovery/synthesize.md" "ships no discovery:synthesize"
assert_equal "$(python3 -c "import json,sys; print('discovery:synthesize' in json.load(open(sys.argv[1]))['commands'])" "$OUT/.claude-plugin/plugin.json" 2>/dev/null)" "False" "plugin.json maps no discovery:synthesize"
if grep -q "synthesis.md" "$OUT/commands/discovery/approve.md" && ! grep -q "suggest \`discovery:synthesize" "$OUT/commands/discovery/approve.md"; then
    pass "discovery:approve synthesizes instead of refusing"
else
    fail "discovery:approve synthesizes instead of refusing"
fi

# The nine capability agents (decision 1); plugin agents ignore frontmatter hooks, so none carry any (decision 5a)
AGENTS="adjudicator architect assumption-checker code-reader doc-writer reviewer security-prober test-writer verifier"
assert_equal "$(cd "$OUT/agents" 2>/dev/null && ls *.md | sed 's/\.md$//' | LC_ALL=C sort | tr '\n' ' ')" "$AGENTS " "ships exactly the nine agents"
fm() { sed -n '2,/^---$/p' "$OUT/agents/$1.md" 2>/dev/null | grep "^$2:" | cut -d: -f2- | sed 's/^ *//'; }
for a in $AGENTS; do
    assert_equal "$(fm "$a" name)" "$a" "agent $a names itself"
    if [ -n "$(fm "$a" description)" ]; then pass "agent $a has a description"; else fail "agent $a has a description"; fi
    case " $(fm "$a" tools | tr -d ',') " in *" Skill "*) pass "agent $a can load skills" ;; *) fail "agent $a can load skills" ;; esac
    if grep -q '^hooks:' "$OUT/agents/$a.md" 2>/dev/null; then fail "agent $a carries no hooks"; else pass "agent $a carries no hooks"; fi
done
# Intake goal runs write each item in one pass: the brief may turn a stop into a Checkpoint draft
for a in $AGENTS; do
    if grep -qF "In a goal run the brief may tell you not to stop there" "$OUT/agents/$a.md" 2>/dev/null && grep -qF "Checkpoint draft:" "$OUT/agents/$a.md"; then
        pass "agent $a records a Checkpoint draft when a goal-run brief says to keep going"
    else
        fail "agent $a records a Checkpoint draft when a goal-run brief says to keep going"
    fi
done
if grep -qF "A fact-pass brief may name no procedure" "$OUT/agents/code-reader.md" 2>/dev/null; then pass "code-reader takes a fact-pass brief with no procedure"; else fail "code-reader takes a fact-pass brief with no procedure"; fi
for a in code-reader assumption-checker; do
    case " $(fm "$a" tools | tr -d ',') " in *" Write "* | *" Edit "* | *" Bash "*) fail "agent $a only reads" ;; *) pass "agent $a only reads" ;; esac
done

# One intake command over the 23 procedures under references/intake/procedures/
PROCS="adjudicate create-onboarding create-system-description document-analytics document-api document-authorization document-codebase document-config document-data-model document-features document-file-tree document-glossary document-integrations document-security document-user-flow document-user-model existing-docs tech-debt testing-authorization testing-features testing-owasp testing-setup testing-user-flows"
assert_equal "$(cd "$OUT/references/intake/procedures" 2>/dev/null && ls *.md | sed 's/\.md$//' | LC_ALL=C sort | tr '\n' ' ')" "$PROCS " "ships the 23 intake procedures"
assert_exists "$OUT/commands/intake.md" "ships commands/intake.md"
assert_not_exists "$OUT/commands/intake" "ships no intake:* commands"
# git reads trailers only from the last paragraph: Claude Code appends Co-Authored-By after a blank line
if grep -q "no blank line between them" "$OUT/commands/intake.md"; then pass "intake keeps its Intake: trailer in the last paragraph"; else fail "intake keeps its Intake: trailer in the last paragraph"; fi
assert_equal "$(python3 -c "import json,sys; print(sorted(k for k in json.load(open(sys.argv[1]))['commands'] if k.startswith('intake')))" "$OUT/.claude-plugin/plugin.json" 2>/dev/null)" "['intake']" "plugin.json maps intake and no intake:* command"

# The intake flow: what the text tells the main session and the agents to do
has() { if grep -qF -- "$2" "$1" 2>/dev/null; then pass "$3"; else fail "$3"; fi; }
hasnt() { if grep -qF -- "$2" "$1" 2>/dev/null; then fail "$3"; else pass "$3"; fi; }
INTAKE="$OUT/commands/intake.md"
IREF="$OUT/references/intake"
# Goal runs: one agent per item runs discovery and write in one pass; attended runs keep pause and resume
has "$INTAKE" "Goal run: one pass" "intake runs a goal-run item in one pass"
has "$INTAKE" "Checkpoint draft:" "the goal-run agent reports its checkpoint draft"
has "$INTAKE" "Attended: discovery, then resume" "intake keeps pause and resume for attended runs"
hasnt "$INTAKE" "every checkpoint resumes an agent" "intake no longer resumes at every checkpoint"
has "$IREF/rules.md" "In a goal run there is no stop" "rules: a goal-run checkpoint doesn't stop the agent"
hasnt "$IREF/goal-prompt.md" "every checkpoint resumes an agent" "goal prompt no longer resumes at every checkpoint"
# The main session doesn't read the procedure: it takes the skills list with sed, and every brief names the path,
# where the intake eval opens the item's window (scripts/eval_intake_run.py, item_opens)
hasnt "$INTAKE" "**Read the procedure** in this session" "intake doesn't read the whole procedure in the main session"
has "$INTAKE" "sed -n '/^## Skills to load/,/^## /p'" "intake takes the procedure's skills list with sed"
has "$INTAKE" "Procedure: <plugin root>/references/intake/procedures/<procedure>.md" "the brief names the procedure path"
# Read-only work runs in parallel; the next writer starts before the last item is committed (ir-5)
has "$INTAKE" "### Read-only work in parallel" "intake runs read-only work in parallel"
has "$INTAKE" "start the next item's \`code-reader\` fact pass" "intake starts the next item's fact pass while the current item writes"
has "$INTAKE" "in one message" "intake starts independent code-readers in one message"
has "$INTAKE" "never a procedure path" "an early fact brief opens no eval window"
has "$INTAKE" "the next writer starts once the last report is in" "intake starts the next writer before the commit"
has "$INTAKE" "git add -- <the paths under Changed files:>" "intake stages only the item's changed files"
has "$INTAKE" "\`code-reader\` agents may run beside the writer" "rules: readers run beside the writer"
# testing-owasp rates a dependency advisory by the reach shown in this app, not by the advisory's score
has "$IREF/procedures/testing-owasp.md" "With no exposure path shown in this app, the finding is Low" "testing-owasp: an advisory with no exposure path is Low"
# The findings-tracker item carries a fixed trailer; the eval still sees no `intake:<cmd>` item on its line
TRACKER_ITEM=$(grep -F -- '- [ ] Start the findings tracker:' "$IREF/checklist.md")
case "$TRACKER_ITEM" in *'commit trailer `Intake: intake:findings-tracker`') pass "the tracker item names its fixed trailer" ;; *) fail "the tracker item names its fixed trailer" ;; esac
case "$TRACKER_ITEM" in *'`intake:'*) fail "the tracker item stays a no-procedure item for the eval" ;; *) pass "the tracker item stays a no-procedure item for the eval" ;; esac
has "$INTAKE" "the trailer its checklist line names" "intake commits a no-procedure item with the trailer its line names"
has "$IREF/goal-prompt.md" "the trailer its checklist line names" "the goal prompt commits a no-procedure item with the trailer its line names"
for p in $PROCS; do
    if [ "$(grep -c '^## Skills to load$' "$IREF/procedures/$p.md")" = 1 ]; then pass "$p has one Skills to load heading"; else fail "$p has one Skills to load heading"; fi
done
# A lean main-session step: the agent runs the item's checks and drafts the note and commit message;
# the main session reviews the diff, reruns a check only with a reason, pastes the note and commits
has "$IREF/rules.md" "## The item report" "rules: the agent ends with a fixed item report"
for k in "Changed files:" "Checks:" "Checklist note:" "Commit message:"; do
    has "$IREF/rules.md" "$k" "rules: the item report carries $k"
done
has "$INTAKE" "the item report in rules.md" "the brief asks for the item report"
has "$INTAKE" "Rerun a check the agent ran only when" "intake reruns an agent's check only with a reason"
hasnt "$INTAKE" "and the project's test command for a testing item, and read the fresh output" "intake no longer reruns every item's checks"
has "$INTAKE" "Paste the drafted note" "intake pastes the agent's drafted note"
has "$INTAKE" "Agents never commit" "agents still never commit"
hasnt "$IREF/goal-prompt.md" "run-and-verify phase, then \`<test:all command>\`" "the goal prompt doesn't rerun test:all after every item"
has "$IREF/goal-prompt.md" "counted from docs/intake-findings.md" "the final report counts findings by severity from the tracker, not from memory"
# Parallel testing writers: the three Phase 3 items after testing-setup write at once; the command assigns ids
has "$INTAKE" "### Parallel testing writers" "intake runs the three testing writers in parallel"
hasnt "$INTAKE" "\`F-P<slot>-<n>\`" "no provisional finding ids: rubric intake-file numbers the findings"
has "$INTAKE" "in checklist order (\`testing-features\`, \`testing-authorization\`, \`testing-owasp\`, \`testing-user-flows\`)" "intake assigns ids and commits in checklist order"
has "$INTAKE" "Fall back to serial" "intake falls back to serial on a shared file"
for c in docs harness tests-and-findings final; do has "$IREF/checklist.md" "- [ ] \`check:$c\`" "the checklist template has the check:$c item"; done
# Observe then judge: adjudicators replace the dismissals review; testing-setup follows check:docs directly
assert_equal "$(grep -E -- '^- \[ \] `(check:docs|intake:testing-setup)`' "$IREF/checklist.md" | sed -E 's/^- \[ \] `([^`]+)`.*/\1/' | tr '\n' ' ')" "check:docs intake:testing-setup " "the checklist template has testing-setup after check:docs"
hasnt "$IREF/checklist.md" "review-dismissals" "the checklist template has no review-dismissals item"
hasnt "$INTAKE" "review-dismissals" "intake no longer runs the dismissals review"
has "$INTAKE" "### Judging observations" "intake says how adjudicators judge the observations"
has "$INTAKE" "rubric intake-check <name> 2>&1" "intake runs its check items itself"
has "$INTAKE" "one grader agent per check, one that is not the writer" "each intake check starts one grader that is not the writer"
hasnt "$IREF/procedures/document-authorization.md" "second pass" "document-authorization has no blind second pass"
has "$INTAKE" "each brief names its own procedure path" "each parallel brief names its procedure for the eval"
has "$INTAKE" "starts writing agents in waves" "rules: writers run in waves and the testing batch"
has "$INTAKE" "runs \`rubric intake-file\`, which writes the tracker" "findings: the command files the verdicts with rubric intake-file"

# Repo-only content stays out
for path in .claude-plugin/marketplace.json CLAUDE.md site docs scripts assets research specs evals .serena .github version.json pyproject.toml; do
    assert_not_exists "$OUT/$path" "excludes $path"
done

# Only these top-level entries ship
assert_equal "$(cd "$OUT" 2>/dev/null && ls -A | LC_ALL=C sort | tr '\n' ' ')" ".claude-plugin LICENSE README.md agents commands references runtime skills " "ships only the plugin's own entries"

echo ""
echo "Results: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
