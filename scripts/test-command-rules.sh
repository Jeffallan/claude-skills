#!/usr/bin/env bash
#
# Test that the workflow commands carry the rules the v0.5.0 pilots showed
# they need: parallel read-only agents, no self-scheduling, missing metrics,
# the config wizard's tracker pick, triage keeping every ticket, and ticket
# evidence kept in the repo.
#
# Usage: bash scripts/test-command-rules.sh
# Exit codes: 0 = all tests pass, 1 = failure

set -euo pipefail

PASS=0
FAIL=0
pass() { PASS=$((PASS + 1)); echo "  PASS: $1"; }
fail() { FAIL=$((FAIL + 1)); echo "  FAIL: $1"; }
assert_contains() {
    if grep -qF -- "$2" "$1" 2>/dev/null; then pass "$3"; else fail "$3 ('$2' missing from $1)"; fi
}
assert_not_contains() {
    if grep -qF -- "$2" "$1" 2>/dev/null; then fail "$3 ('$2' found in $1)"; else pass "$3"; fi
}

PLUGIN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/plugin"
CMD="$PLUGIN/commands"
REF="$PLUGIN/references"

echo "parallel read-only agents"
for f in spec/create spec/triage spec/diff spec/review discovery/create discovery/approve ticket/execute; do
    assert_contains "$CMD/$f.md" "in one message" "$f starts its independent read-only agents in one message"
done

echo "no self-scheduling"
n=$(grep -cF "never schedule a fallback" "$CMD/spec/review.md" || true)
if [ "$n" -ge 2 ]; then pass "spec:review keeps the no-fallback rule at both review steps"; else fail "spec:review keeps the no-fallback rule at both review steps (found $n)"; fi
ask_block=$(sed -n '/^## Shared ask rules$/,/^## Judging a run$/p' "$REF/specs/launch.md" | sed -n '/"ask": \[/,/\]/p')
for tool in ScheduleWakeup CronCreate RemoteTrigger; do
    if <<<"$ask_block" grep -qF "\"$tool\""; then pass "shared ask rules include $tool"; else fail "shared ask rules include $tool"; fi
    assert_contains "$CMD/spec/create.md" "$tool" "spec:create's settings step names $tool"
done

echo "decide rules (guard and rubric): a help call never asks, every decision does, the goal deny stays broad"
# Bash's [[ == ]] glob gives `*` the meaning Claude Code gives it: any text, spaces included.
matches_any() { # $1 = command, $2 = rules, one Bash(...) per line
    local rule
    while IFS= read -r rule; do
        rule=${rule#Bash(}; rule=${rule%)}
        # shellcheck disable=SC2053
        [[ $1 == $rule ]] && return 0
    done <<< "$2"
    return 1
}
ask_decide=$(<<<"$ask_block" grep -oE 'Bash\([^"]* decide [^"]*\)' || true)
deny_decide=$(sed -n '/^```bash$/,/^```$/p' "$REF/specs/launch.md" | grep -oE "Bash\([^']* decide [^']*\)" || true)
G='uv run -q --no-project --python ">=3.11" "/p/runtime/guard.pyz"'
real=("$G decide F3 wontfix --spec demo" "$G decide F3 rejection-accepted --spec demo" "$G decide T2 accepted --spec demo"
      "$G decide P1 answered --spec demo" "$G decide F3 revoke --spec demo" "$G decide --spec demo T2 accepted"
      "$G decide T2 accepted" "python -m ticket_guard decide F3 \"wontfix\" --spec=demo" "/p/runtime decide F3 revoke"
      "${G/guard.pyz/rubric.pyz} decide T2 accepted --spec demo" "rubric decide F3 wontfix --spec demo"
      "python -m rubric decide P1 answered --spec demo" "python3 -m rubric decide F3 revoke --spec demo"
      "guard decide T2 accepted --spec demo")
helps=("$G decide --help" "$G decide -h" "python -m ticket_guard decide --help" "rubric decide --help")
for c in "${real[@]}"; do
    if matches_any "$c" "$ask_decide"; then pass "an ask rule matches: $c"; else fail "an ask rule matches: $c"; fi
    if matches_any "$c" "$deny_decide"; then pass "a goal deny rule matches: $c"; else fail "a goal deny rule matches: $c"; fi
done
for c in "${helps[@]}"; do
    if matches_any "$c" "$ask_decide"; then fail "no ask rule matches: $c"; else pass "no ask rule matches: $c"; fi
    if matches_any "$c" "$deny_decide"; then pass "a goal deny rule still matches: $c"; else fail "a goal deny rule still matches: $c"; fi
done

echo "missing metrics"
step1=$(sed -n '/^## Step 1: Checks$/,/^## Step 2: Code grader$/p' "$CMD/spec/review.md")
for s in "did not run" "AskUserQuestion" "goal mode"; do
    if <<<"$step1" grep -qF "$s"; then pass "spec:review Step 1 handles a metric that did not run ($s)"; else fail "spec:review Step 1 handles a metric that did not run ($s)"; fi
done
step4=$(sed -n '/^## Step 4: RED$/,/^## Step 5: Implement$/p' "$CMD/ticket/execute.md")
if <<<"$step4" grep -qF "did not run"; then pass "ticket:execute refuses a refactor ticket whose metric did not run"; else fail "ticket:execute refuses a refactor ticket whose metric did not run"; fi

echo "missing metrics: exit 3 and the missing list"
for s in "rubric metrics <spec-name> --json" "exits 3" "\`missing\`"; do
    if <<<"$step1" grep -qF -- "$s"; then pass "spec:review Step 1 keys the warning on the JSON run ($s)"; else fail "spec:review Step 1 keys the warning on the JSON run ($s)"; fi
done
for s in "Not installed, so unmeasured:" "No metric tool ran (not installed:"; do
    if <<<"$step4" grep -qF -- "$s"; then pass "ticket:execute reads the missing line in metrics.md ($s)"; else fail "ticket:execute reads the missing line in metrics.md ($s)"; fi
done

echo "verifier: a refactor fix whose proving tool is missing is never proven"
VER="$REF/review/verifier.md"
for s in "rubric metrics <spec-name> --json" "\`missing\`" "exits 3" "never claimed proven"; do
    assert_contains "$VER" "$s" "verifier.md refuses a refactor proof without its tool ($s)"
done

echo "docs the diff adds (guard docs-affected dropped, owner decision 13)"
assert_not_contains "$CMD/spec/complete.md" "docs-affected" "spec:complete runs no docs-affected step"
assert_contains "$CMD/spec/complete.md" "add each doc the spec added (\`git diff --name-only --diff-filter=A <merge-base>...HEAD\`)" "spec:complete adds each added doc to the docs index"

echo "spec:complete has no docs:verify since rrf-8: the docs group and the docs graders check the docs"
COMPLETE="$CMD/spec/complete.md"
assert_not_contains "$COMPLETE" "docs:verify" "spec:complete no longer runs docs:verify"
assert_not_contains "$COMPLETE" "| Docs verify |" "the completion report has no Docs verify row"
assert_not_contains "$CMD/spec/complete.yaml" "review/docs-verify.md" "complete.yaml lists no docs:verify report"
assert_not_contains "$REF/specs/layout.md" "review/docs-verify.md" "the spec layout lists no review/docs-verify.md"
assert_not_contains "$PLUGIN/../docs/workflow/spec-complete.md" "docs:verify" "the spec:complete page no longer explains docs:verify"
assert_not_contains "$PLUGIN/../docs/WORKFLOW_COMMANDS.md" "docs:verify" "WORKFLOW_COMMANDS no longer mentions docs:verify"
step7=$(sed -n '/^## Step 7: Close tickets and the group$/,/^## Report$/p' "$COMPLETE")
if <<<"$step7" grep -qF "filed them in Step 2"; then pass "Step 7 points at Step 2 for the text tracker's follow-ups"; else fail "Step 7 points at Step 2 for the text tracker's follow-ups"; fi

echo "specs that live only on the current branch"
assert_contains "$CMD/spec/status.md" "| Unbranched (on <branch>) |" "spec:status explains the Unbranched state"
for f in spec/diff common-ground; do
    assert_contains "$CMD/$f.md" "\`Unbranched\` (any branch)" "$f counts an Unbranched spec as outstanding"
done

echo "owner revokes a decision"

echo "config wizard"
OPS="$REF/adapters/operations.md"
assert_not_contains "$OPS" "MCP server among the session's tools: recommend" "a connected MCP server alone never makes the recommendation"
assert_contains "$OPS" "never the recommendation on its own" "the wizard lists a connected MCP server as available only"
for s in "existing config" "tickets/" "ticket CLI" "remote"; do
    assert_contains "$OPS" "$s" "the wizard recommends from the repo signal '$s'"
done
assert_contains "$OPS" "a ticket skill committed in the repo (\`.claude/skills/\`)" "a ticket skill counts only when the repo commits it"
assert_contains "$OPS" "Skills and MCP servers the session loaded from elsewhere" "the wizard ignores session-only skills and servers for the recommendation"

echo "triage keeps every ticket"
TRIAGE="$CMD/spec/triage.md"
assert_contains "$TRIAGE" "Keep every ticket the owner asked about" "spec:triage groups every ticket the owner asked about"
assert_contains "$TRIAGE" "Contradictions are \`spec:create\`'s job" "spec:triage leaves contradictions to spec:create"
assert_contains "$TRIAGE" "a suggestion the owner can take" "spec:triage proposes splits only as a suggestion"
assert_not_contains "$TRIAGE" "| Real unknowns (nobody can write acceptance criteria yet) | Left ungrouped;" "spec:triage never leaves an asked-about unknown out"

echo "ticket evidence lives in the repo"
for f in ticket/execute ticket/complete; do
    assert_contains "$CMD/$f.md" "never a scratch path" "$f keeps RED and GREEN scripts in the repo"
done
assert_contains "$CMD/ticket/execute.md" "review/repro/" "ticket:execute runs a fix ticket's reproduction from review/repro/"

echo "intake procedure pages: the checkpoint stops only attended runs"
n=0
for f in "$PLUGIN"/../docs/workflow/intake-*.md; do
    case "$f" in */intake-phase.md) continue ;; esac
    grep -qF "checkpoint" "$f" || continue
    n=$((n + 1))
    assert_contains "$f" "as a draft in the checklist note and goes on" "$(basename "$f") says a goal run drafts the scope and goes on"
done
if [ "$n" -eq 13 ]; then pass "13 procedure pages name the checkpoint"; else fail "13 procedure pages name the checkpoint (found $n)"; fi

# a blocked layer keeps exit 0 but is reported: the count and reason in Checks, never read as green
assert_contains "$REF/intake/rules.md" "blocked count and its reason" "rules: a blocked layer's count and reason are reported"
assert_contains "$REF/intake/rules.md" "exit 0 with blocked tests is not a green suite" "rules: exit 0 with blocked tests is not green"
assert_contains "$CMD/intake.md" "blocked count" "intake: the end-of-run suite reads the blocked count"
after_last=$(sed -n '/^## After the last item$/,/^## Rules$/p' "$CMD/intake.md")
final_report=$(sed -n '/^<final_report>$/,/^<\/final_report>$/p' "$REF/intake/goal-prompt.md")
for s in "blocked count" "each blocked layer"; do
    if <<<"$after_last" grep -qF "$s"; then pass "intake's final report states the suite's $s"; else fail "intake's final report states the suite's $s"; fi
    if <<<"$final_report" grep -qF "$s"; then pass "the goal prompt's final report states the suite's $s"; else fail "the goal prompt's final report states the suite's $s"; fi
done

assert_contains "$REF/intake/rules.md" "names its finding id in the row itself" "rules: a table-driven row names its finding id, never through a default"
# shared caches outside the repo are never pruned; a browser install skips Playwright's cleanup
assert_contains "$REF/intake/rules.md" "never deletes or prunes a shared cache outside the repo" "rules: intake never prunes a shared cache"
assert_contains "$REF/intake/procedures/testing-setup.md" "PLAYWRIGHT_SKIP_BROWSER_GC=1" "testing-setup: browser installs skip Playwright's cleanup"
# a matrix cell that can't apply skips with an n/a: reason, not as a bug test
assert_contains "$REF/intake/procedures/testing-authorization.md" "skips with an \`n/a: <reason>\` message" "testing-authorization: n/a cells skip with an n/a: reason"
echo "command text agrees with itself"
assert_not_contains "$CMD/spec/create.md" "No tracker write outside Step 6" "spec:create's rules name Step 5, where its tracker writes are"
assert_contains "$CMD/spec/create.md" "No tracker write outside Step 5" "spec:create keeps tracker writes in Step 5"
assert_contains "$CMD/spec/create.md" 'Run `rubric launch <spec-name>` and `rubric launch <spec-name> --batch`, and print each command'"'"'s output unchanged' "spec:create prints rubric's launch commands"
assert_not_contains "$CMD/spec/create.md" "Print, filled in from" "spec:create fills no launch template by hand"
# spec:review prints no launch command since rrf-4 dropped its triage fix round
for name in complete; do
    assert_contains "$CMD/spec/$name.md" 'Run `rubric launch <spec-name>` and `rubric launch <spec-name> --batch`, print each command'"'"'s output unchanged with any `warning:` line it printed' "spec:$name prints rubric's launch commands and its warnings"
    assert_not_contains "$CMD/spec/$name.md" "Print the launch commands from" "spec:$name fills no launch command in by hand"
done
assert_not_contains "$CMD/spec/create.md" 'test-files' "spec:create has no guard test-files step (guard-removal)"
if grep -qE '[^ ] 1\. Read `\.claude/workflow-config\.json`' "$CMD/spec/create.md"; then fail "spec:create's Setup list starts on its own line"; else pass "spec:create's Setup list starts on its own line"; fi
# #524: spec:create checks the plan before it commits it
plan_step=$(sed -n '/^## Step 6: Goal prompt and commit$/,/^## Step 7/p' "$CMD/spec/create.md")
check_line=$(<<<"$plan_step" grep -nF 'Run `rubric plan-check <spec-name>`' | head -1 | cut -d: -f1 || true)
commit_line=$(<<<"$plan_step" grep -nF 'docs(<spec-name>): plan the spec' | head -1 | cut -d: -f1 || true)
if [ -n "$check_line" ] && [ -n "$commit_line" ] && [ "$check_line" -lt "$commit_line" ]; then pass "spec:create runs rubric plan-check before the plan commit"; else fail "spec:create runs rubric plan-check before the plan commit"; fi
if <<<"$plan_step" grep -qF "Never commit a plan that fails it"; then pass "spec:create refuses to commit a plan that fails plan-check"; else fail "spec:create refuses to commit a plan that fails plan-check"; fi
assert_not_contains "$CMD/discovery/approve.md" "routed items to research (\`sources/\` holds files)" "discovery:approve's empty-sources stop is reachable"
assert_contains "$CMD/discovery/create.md" "**Status:** Proposed | Research | Ready for approval | Tickets created" "discovery:create's status list holds the status discovery:approve sets"
flow=$(sed -n '/^```mermaid$/,/^```$/p' "$CMD/intake.md")
case "$flow" in *"testing-features, testing-user-flows"*) pass "intake's flow runs testing-user-flows in the parallel batch" ;; *) fail "intake's flow runs testing-user-flows in the parallel batch" ;; esac
case "$flow" in *"--> uf[testing-user-flows"*) fail "intake's flow has no serial testing-user-flows node" ;; *) pass "intake's flow has no serial testing-user-flows node" ;; esac
assert_not_contains "$REF/intake/procedures/document-codebase.md" "This is the first item of the intake checklist" "document-codebase doesn't claim the first checklist item"
owasp_when=$(sed -n '/^## When to use$/,/^## Skills to load$/p' "$REF/intake/procedures/testing-owasp.md")
case "$owasp_when" in *"after \`intake:testing-setup\`, \`intake:testing-authorization\`"*) fail "testing-owasp runs beside testing-authorization, not after it" ;; *) pass "testing-owasp runs beside testing-authorization, not after it" ;; esac
assert_contains "$REF/intake/checklist.md" "One item per command, in order, except the waves of Phase 1" "the checklist's in-order rule names the waves and the parallel testing batch"
assert_contains "$CMD/spec/current.md" "(\`wired\`, \`built, not wired\`, \`planned\`)" "spec:current quotes its three component statuses"

assert_not_contains "$CMD/spec/diff.md" "Run \`spec:current\` first, or" "spec:diff sends a repo with no description to intake, since spec:current stops too"
assert_not_contains "$REF/specs/templates/goal-prompt.md" "<pin>" "the goal-prompt template asks for no pin it doesn't hold"
assert_contains "$CMD/spec/triage.yaml" "a grouping" "triage.yaml's scope names the grouping form"
assert_not_contains "$CMD/ticket/complete.yaml" "ran in this session" "ticket:complete's id is optional while a marker exists, from any session"
assert_contains "$REF/intake/procedures/testing-setup.md" "plus the aggregate \`test:all\`" "testing-setup names the test:all script the checklist requires"
assert_contains "$REF/intake/procedures/testing-setup.md" "\`uv add --dev pytest-cov\`" "testing-setup puts Python test tools in a dev group"

echo "common-ground is attended only"
CGC="$CMD/common-ground.md"
cg_guard=$(sed -n '/^## Unattended guard$/,/^---$/p' "$CGC")
for s in "BLOCKED: common-ground needs the owner" "wrong-session stop" "\`--list\`" "write nothing"; do
    if <<<"$cg_guard" grep -qF -- "$s"; then pass "common-ground's guard says $s"; else fail "common-ground's guard says $s"; fi
done
assert_contains "$CMD/common-ground.yaml" "unattended: false" "common-ground.yaml marks it attended only"
assert_contains "$CMD/discovery/create.yaml" "unattended: true" "discovery/create.yaml runs under a goal (it skips the interviews), as WORKFLOW_COMMANDS says"
attended_row=$(grep -F '| Attended-only commands |' "$REF/specs/unattended.md")
case "$attended_row" in *'`common-ground`'*) pass "unattended.md lists common-ground as attended only" ;; *) fail "unattended.md lists common-ground as attended only" ;; esac
assert_contains "$PLUGIN/../docs/workflow/common-ground.md" "BLOCKED: common-ground needs the owner" "the common-ground page explains its goal-run stop"

echo "assumptions.md extracts every present-tense claim and every uses-relation"
ASM="$REF/specs/assumptions.md"
assert_contains "$ASM" "Every sentence that says how the system works now is an assumption" "assumptions.md: present-tense claims are always listed"
assert_contains "$ASM" "list \"A can reach B\" as its own \`interface\` assumption" "assumptions.md: a uses-relation gets its own reach row"
assert_contains "$ASM" "When an open finding in \`docs/current-state.json\` touches the assumption, name it in **Checked against** as well" "assumptions.md: an open finding that touches an assumption is cited beside its code"
assert_contains "$CMD/spec/diff.md" "Print the banner line exactly as written" "spec:diff prints its plan banner verbatim"

echo "an assumption the spec relies on but neither exists nor gets built is a conflict"
rule="relies on something that doesn't exist and the spec doesn't build it, the verdict is \`conflicts\`"
assert_contains "$CGC" "$rule" "common-ground: unbuilt reliance is a conflict"
assert_contains "$PLUGIN/agents/assumption-checker.md" "$rule" "assumption-checker: unbuilt reliance is a conflict"

echo "common-ground reports every assumption as its own row with a bare verdict"
cg_report=$(sed -n '/^4\. \*\*Report\*\*/,/^The agent only reads/p' "$CGC")
for s in "every assumption as its own row" "holds included" "never group or elide" "exactly one of \`holds\`, \`conflicts\` or \`unknown\`" "a caveat goes in the Fix or Source column"; do
    if <<<"$cg_report" grep -qF -- "$s"; then pass "common-ground's report step says $s"; else fail "common-ground's report step says $s"; fi
done

echo "common-ground briefs the assumption-checker without verdict hints"
cg_check=$(sed -n '/^3\. \*\*Check them\.\*\*/,/^4\. \*\*Report\*\*/p' "$CGC")
s="carries only the assumption list and the checker's fixed rules, never hints about what a verdict should be"
if <<<"$cg_check" grep -qF -- "$s"; then pass "common-ground's check step keeps verdict hints out of the brief"; else fail "common-ground's check step keeps verdict hints out of the brief"; fi

echo "common-ground --graph lives in the index, so a regenerated ground file keeps it"
FM="$REF/common-ground/file-management.md"
schema=$(sed -n '/^### Schema$/,/^### Field Definitions$/p' "$FM")
case "$schema" in *'"graph": {'*'"mermaid":'*) pass "the index schema has a graph field" ;; *) fail "the index schema has a graph field" ;; esac
assert_contains "$FM" "| \`graph\` | object or null |" "the field table defines graph"
assert_contains "$FM" "renders \`graph\` as its \`## Reasoning Graph\` section" "regenerating COMMON-GROUND.md renders the stored graph"
graph_mode=$(sed -n '/^## --graph Mode$/,/^### Output Format$/p' "$CMD/common-ground.md")
for s in "ground.index.json" "\`graph\`" "regenerate"; do
    if <<<"$graph_mode" grep -qF -- "$s"; then pass "--graph stores the graph through the index ($s)"; else fail "--graph stores the graph through the index ($s)"; fi
done
if <<<"$graph_mode" grep -qF "Update \`COMMON-GROUND.md\` with embedded"; then fail "--graph never edits COMMON-GROUND.md directly"; else pass "--graph never edits COMMON-GROUND.md directly"; fi
assert_contains "$REF/common-ground/reasoning-graph.md" "stored in \`ground.index.json\`" "reasoning-graph.md keeps the graph in the index"

echo "spec:triage confirms each tracker write itself when no ask rules exist yet"
tri5=$(sed -n '/^## Step 5: Write$/,/^## /p' "$CMD/spec/triage.md" | sed '$d')
for s in ".claude/settings.json" "first triage" "its own \`AskUserQuestion\`" "before making it"; do
    if <<<"$tri5" grep -qF -- "$s"; then pass "spec:triage Step 5 handles missing ask rules ($s)"; else fail "spec:triage Step 5 handles missing ask rules ($s)"; fi
done
assert_contains "$PLUGIN/../docs/workflow/spec-triage.md" "its own question" "the spec:triage page says a first triage asks before each tracker write"

echo "command metadata matches what the commands do"
EXY="$CMD/ticket/execute.yaml"
if <<<"$(sed -n '/^requires:/,/^status:/p' "$EXY")" grep -qF "ticketing"; then fail "ticket:execute requires no tracker"; else pass "ticket:execute requires no tracker"; fi
assert_contains "$EXY" "adapter-operations: []" "ticket:execute uses no adapter operation"
assert_contains "$PLUGIN/../docs/workflow/workflow-definition-schema.md" "\`repeat\` and \`run_once\` count different things" "the schema explains repeat beside run_once"
grouping='argument-hint: "[ticket-ids | tracker-query | discovery:<topic> | grouping]"'
assert_contains "$CMD/spec/triage.md" "$grouping" "spec:triage's hint names the grouping form"
assert_contains "$CMD/spec/triage.yaml" "$grouping" "triage.yaml's hint names the grouping form"

echo "document-authorization's batch hand-back is an expected stop"

echo "spec:current moves the description's verified: to the commit it was checked against"
cur2=$(sed -n '/^## Step 2: Update the system description$/,/^## Step 3: Compile the current state$/p' "$CMD/spec/current.md")
for s in "\`verified:\`" "git rev-parse --short HEAD" "rubric docs-check"; do
    if <<<"$cur2" grep -qF -- "$s"; then pass "spec:current Step 2 bumps verified: ($s)"; else fail "spec:current Step 2 bumps verified: ($s)"; fi
done
assert_contains "$PLUGIN/../docs/workflow/spec-current.md" "\`verified:\`" "the spec:current page says the fold moves verified:"
if <<<"$cur2" grep -qF -- "does not block it"; then pass "spec:current Step 2: a docs-check row for another doc does not block the commit"; else fail "spec:current Step 2: a docs-check row for another doc does not block the commit"; fi
assert_contains "$PLUGIN/../docs/workflow/spec-current.md" "does not block it" "the spec:current page says a docs-check row for another doc does not block the commit"
assert_contains "$REF/intake/rules.md" "example-citations" "rules.md documents the example-citations frontmatter key"

echo "spec:current states the steps its first real run had to work out (#511)"
PAGE="$PLUGIN/../docs/workflow/spec-current.md"
PROC="$REF/intake/procedures/create-system-description.md"
for s in "\`**Last updated:**\`" "rubric current-state --check"; do
    if <<<"$cur2" grep -qF -- "$s"; then pass "spec:current Step 2 moves the Last updated line ($s)"; else fail "spec:current Step 2 moves the Last updated line ($s)"; fi
done
assert_contains "$PAGE" "\`**Last updated:**\`" "the spec:current page says the fold moves the Last updated line"
for s in "No completed spec is missing from the Change history" "fold the code changes since <sha> into the system description"; do
    if <<<"$cur2" grep -qF -- "$s"; then pass "spec:current Step 2 covers a run with no newly completed spec ($s)"; else fail "spec:current Step 2 covers a run with no newly completed spec ($s)"; fi
done
phase3=$(sed -n '/^### Phase 3: Plan the pass$/,/^### Phase 4: Write$/p' "$PROC")
case "$phase3" in *"No completed spec is missing from the Change history"*) pass "create-system-description's incremental pass covers code changes with no new spec" ;; *) fail "create-system-description's incremental pass covers code changes with no new spec" ;; esac
assert_contains "$PAGE" "no spec was completed since the last run" "the spec:current page covers a run with no newly completed spec"
for skill in $(sed -n '/^## Skills to load$/,/^## Workflow$/p' "$PROC" | grep -oE '^- \*\*`fullstack-dev-skills:[a-z-]+' | grep -oE 'fullstack-dev-skills:[a-z-]+'); do
    if <<<"$cur2" grep -qF -- "$skill"; then pass "spec:current's architect brief names $skill"; else fail "spec:current's architect brief names $skill"; fi
done
assert_not_contains "$CMD/spec/current.md" "| Component | Status | Source |" "spec:current's report has no Source column that repeats one value"
assert_contains "$CMD/spec/current.md" "| Component | Status | Wired by |" "spec:current's report gives each component's call path"
assert_contains "$PAGE" "the call path that wires it" "the spec:current page says the report gives each component's call path"

echo "security findings never commit reproduction detail, at any severity, in any repo"
FINDINGS="$REF/intake/findings.md"
RESTRICTED="docs/intake-findings-restricted.md"
assert_contains "$FINDINGS" "never goes in a committed file, at any severity, in any repo, private ones included" "findings: security reproduction detail never goes in a committed file"
assert_contains "$FINDINGS" "They are the exposure that remains" "findings: the committed tests are named as the remaining exposure"
assert_not_contains "$FINDINGS" "Private to the owner's team" "findings: no private-repo exception"
assert_not_contains "$FINDINGS" "gh repo view --json visibility" "findings: no visibility check"
for f in agents/security-prober.md commands/intake.md references/intake/access-control.md references/intake/procedures/testing-authorization.md references/intake/procedures/testing-owasp.md references/intake/procedures/document-security.md references/intake/procedures/document-authorization.md; do
    assert_contains "$PLUGIN/$f" "$RESTRICTED" "$f sends security reproduction detail to the restricted file"
done
assert_not_contains "$PLUGIN/agents/security-prober.md" "only in the test and the findings tracker" "security-prober no longer puts reproduction detail in the tracker"
assert_contains "$PLUGIN/../docs/INTAKE.md" "at any severity" "the Intake guide states the rule for every security finding"

echo "every attended-only guard ends with the BLOCKED line followed by git status --short (unattended.md)"
while IFS= read -r line; do
    f=${line%%:*}
    case "$line" in *'git status --short'*) pass "$(basename "$f") guard prints git status after BLOCKED" ;; *) fail "$(basename "$f") guard prints git status after BLOCKED" ;; esac
done < <(grep -rn 'needs the owner`' "$PLUGIN/commands")

echo "a plan names the test files that hold each ticket's RED check"
TPL="$REF/specs/templates/implementation-plan.md"
if <<<"$(grep -A1 -F -- '**RED:** <the failing test' "$TPL")" grep -qF -- '**RED files:** <repo paths, comma separated> | none'; then pass "the plan template has a RED files line directly under RED"; else fail "the plan template has a RED files line directly under RED"; fi
assert_contains "$TPL" "\`none\` is only for \`stand-in\` and \`refactor\` tickets" "the plan template keeps none for stand-in and refactor tickets"
assert_contains "$CMD/ticket/execute.md" "its \`RED files:\` line" "ticket:execute requires the RED files line and writes its tests there"
assert_contains "$CMD/spec/create.md" "a \`RED files:\` line" "spec:create writes a RED files line in each section"

echo "the verify commands are no longer timed at planning (guard rerun removed)"
assert_not_contains "$CMD/spec/create.md" 'guard rerun' "spec:create runs no guard rerun"
assert_contains "$PLUGIN/../docs/TRACKER_SETUP.md" "They run once per ticket, in \`ticket:complete\` before the commit" "the setup guide says verify runs once per ticket"

echo "spec:create shows each planned test failing, in a worktree the agent discards"
create4=$(sed -n '/^## Step 4: Plan$/,/^## Step 5: Planning writes$/p' "$CMD/spec/create.md")
create_rules=$(sed -n '/^## Rules$/,$p' "$CMD/spec/create.md")
for s in "fullstack-dev-skills:test-writer" "isolation: worktree" "Keep the failing lines" "\`git status --short\` is empty"; do
    case "$create4" in *"$s"*) pass "spec:create Step 4 names $s" ;; *) fail "spec:create Step 4 names $s" ;; esac
done
case "$create4" in *"(they only read)"*) fail "spec:create Step 4 no longer says every planning agent only reads" ;; *) pass "spec:create Step 4 no longer says every planning agent only reads" ;; esac
case "$create_rules" in *"inside a temporary worktree it discards"*) pass "spec:create's rules let a subagent write only in a worktree it discards" ;; *) fail "spec:create's rules let a subagent write only in a worktree it discards" ;; esac
assert_not_contains "$CMD/spec/create.md" "Subagents read and return text" "spec:create's rules no longer say subagents only read"
assert_not_contains "$REF/specs/templates/implementation-plan.md" "**Proved:**" "the plan template has no Proved line (owner decision 3)"
assert_contains "$PLUGIN/agents/test-writer.md" "report that \`git status --short\` is empty" "test-writer restores its worktree before it reports"
assert_contains "$PLUGIN/../docs/workflow/spec-create.md" "shows them failing, and discards them" "the spec:create page explains the proof"
assert_contains "$PLUGIN/../docs/WORKFLOW_COMMANDS.md" "| \`intake\`, \`spec:create\` |" "the agents table lists spec:create as a test-writer caller"


echo ""
echo "Results: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
