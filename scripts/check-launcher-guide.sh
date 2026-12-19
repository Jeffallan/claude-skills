#!/usr/bin/env bash
#
# AC31 stand-in, run by hand (outside make test): the commands docs/LAUNCHER_INTERFACE.md shows, run in this repo,
# print what the guide says. Needs claude, gh auth and the network (rubric tickets reads this repo's GitHub issues).
#
# Usage: bash scripts/check-launcher-guide.sh
# Exit codes: 0 = all checks pass, 1 = a check failed

set -uo pipefail

REPO_ROOT="$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)"
passed=0 failed=0
pass() { echo "  PASS: $1"; passed=$((passed + 1)); }
fail() { echo "  FAIL: $1"; failed=$((failed + 1)); }
GUIDE="$REPO_ROOT/docs/LAUNCHER_INTERFACE.md"
SCHEMAS="$REPO_ROOT/plugin/runtime/schemas"
RUBRIC_PYZ="$REPO_ROOT/plugin/runtime/rubric.pyz"
rubric() { python3 "$RUBRIC_PYZ" "$@"; }
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

# validate FILE SCHEMA: exit 0 when FILE matches SCHEMA
validate() {
    uv run -q --no-project --with jsonschema==4.26.0 python -c \
        'import json,sys,jsonschema; jsonschema.Draft202012Validator(json.load(open(sys.argv[2]))).validate(json.load(open(sys.argv[1])))' \
        "$1" "$2" 2>&1
}

# a temp repo with one config, for the exit-code checks
config_repo() {
    local dir="$WORK/$1"
    mkdir -p "$dir/.claude"
    git -C "$dir" init -q -b main
    printf '%s\n' "$2" >"$dir/.claude/workflow-config.json"
    echo "$dir"
}

echo "launcher guide"
cd "$REPO_ROOT"

# --version equals plugin.json
want=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' plugin/.claude-plugin/plugin.json)
got=$(rubric --version)
[ "$got" = "$want" ] && pass "--version prints plugin.json's $want" || fail "--version printed '$got', plugin.json says '$want'"

# the plugin list entry has the fields the guide names
if command -v claude >/dev/null 2>&1; then
    if claude plugin list --json | python3 -c '
import json, sys
entries = [e for e in json.load(sys.stdin) if e.get("id") == "fullstack-dev-skills@fullstack-dev-skills"]
assert entries, "no fullstack-dev-skills@fullstack-dev-skills entry"
assert all({"id", "enabled", "scope", "installPath"} <= set(e) for e in entries), entries
'; then pass "claude plugin list --json has id, enabled, scope and installPath"; else fail "claude plugin list --json entry"; fi
else
    fail "claude is not installed, so the plugin list entry is unchecked"
fi

# next: byte-identical twice, valid
rubric next --json >"$WORK/next1.json" 2>/dev/null
rubric next --json >"$WORK/next2.json" 2>/dev/null
cmp -s "$WORK/next1.json" "$WORK/next2.json" && pass "two next --json runs print the same bytes" || fail "next --json differs between runs"
out=$(validate "$WORK/next1.json" "$SCHEMAS/next.v1.json") && pass "next --json validates against next.v1.json" || fail "next.v1.json: $out"
grep -q 'goal.extraArgs' "$WORK/next1.json" && pass "this repo's goal.extraArgs is in warnings, as the guide says" || fail "no goal.extraArgs warning"

# the guide's steps and modes equal the schema's enums
section=$(sed -n '/^### Steps and modes$/,/^## /p' "$GUIDE")
guide_steps=$(<<<"$section" grep '^| `' | cut -d'|' -f2 | tr -d ' `' | sort | tr '\n' ' ')
guide_modes=$(<<<"$section" grep '^| `' | cut -d'|' -f3 | tr -d ' `' | sort -u | tr '\n' ' ')
schema_steps=$(python3 -c 'import json,sys; print(" ".join(sorted(json.load(open(sys.argv[1]))["properties"]["actions"]["items"]["properties"]["step"]["enum"])))' "$SCHEMAS/next.v1.json")
schema_modes=$(python3 -c 'import json,sys; print(" ".join(sorted(json.load(open(sys.argv[1]))["properties"]["actions"]["items"]["properties"]["mode"]["enum"])))' "$SCHEMAS/next.v1.json")
[ "${guide_steps% }" = "$schema_steps" ] && pass "the guide's steps are the schema's" || fail "guide steps '$guide_steps' vs schema '$schema_steps'"
[ "${guide_modes% }" = "$schema_modes" ] && pass "the guide's modes are the schema's" || fail "guide modes '$guide_modes' vs schema '$schema_modes'"

# tickets, then next --tickets: both valid, and the snapshot's sha256 is the input
if rubric tickets --json >"$WORK/snap.json"; then
    out=$(validate "$WORK/snap.json" "$SCHEMAS/tickets.v1.json") && pass "tickets --json validates against tickets.v1.json" || fail "tickets.v1.json: $out"
    rubric next --json --tickets "$WORK/snap.json" >"$WORK/next3.json" 2>/dev/null
    out=$(validate "$WORK/next3.json" "$SCHEMAS/next.v1.json") && pass "next --json --tickets validates" || fail "next --tickets: $out"
    sum=$( (sha256sum "$WORK/snap.json" 2>/dev/null || shasum -a 256 "$WORK/snap.json") | cut -d' ' -f1)
    got=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["inputs"]["tickets"])' "$WORK/next3.json")
    [ "$got" = "$sum" ] && pass "inputs.tickets is the snapshot's sha256" || fail "inputs.tickets '$got' vs sha256 '$sum'"
else
    fail "tickets --json failed (gh auth and the network are needed)"
fi

# exit codes the guide states, each with empty stdout
expect_2() {  # $1: what; $2: dir; rest: rubric args (env passed by the caller)
    local what=$1 dir=$2
    shift 2
    local out
    out=$(cd "$dir" && rubric "$@" 2>/dev/null)
    local code=$?
    [ "$code" = 2 ] && [ -z "$out" ] && pass "$what exits 2 with empty stdout" || fail "$what exited $code, stdout '${out:0:60}'"
}
mkdir -p "$WORK/plain"
expect_2 "next outside a git repository" "$WORK/plain" next --json
jira=$(config_repo jira '{"tracker":"jira","jira":{"site":"example.atlassian.net","project":"KEY","repoScope":{}}}')
JIRA_EMAIL='' JIRA_API_TOKEN='' expect_2 "tickets with no Jira variables" "$jira" tickets --json
linear=$(config_repo linear '{"tracker":"linear","linear":{"team":"ENG"}}')
LINEAR_API_KEY='' expect_2 "tickets with no LINEAR_API_KEY" "$linear" tickets --json
text=$(config_repo text '{"tracker":"text","text":{"instructions":"docs/tickets.md","ticketsDir":"tickets"}}')
expect_2 "tickets with another text convention" "$text" tickets --json
echo '{"schema": 2}' >"$WORK/bad.json"
expect_2 "next with a bad snapshot" "$REPO_ROOT" next --json --tickets "$WORK/bad.json"

# every rubric line in the guide's bash fences runs (snap.json is written in a temp folder)
lines=$(awk '/^```bash$/{f=1; next} /^```$/{f=0} f && /^rubric /' "$GUIDE")
[ -n "$lines" ] || fail "the guide has no rubric line in a bash fence"
while IFS= read -r line; do
    [ -n "$line" ] || continue
    if (cd "$REPO_ROOT" && eval "${line//snap.json/$WORK\/fence-snap.json}") >/dev/null 2>&1; then
        pass "guide line runs: $line"
    else
        fail "guide line fails: $line"
    fi
done <<<"$lines"

echo ""
echo "Results: $passed passed, $failed failed"
[ "$failed" -eq 0 ]
