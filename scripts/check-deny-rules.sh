#!/usr/bin/env bash
#
# AC17 stand-in, run by hand (outside make test): a real `claude` session started from the checkout root with the
# args `rubric next --json` gives a goal action refuses a Write under text.ticketsDir, and the same session without
# the Edit rule writes there (the control). Spends two short haiku calls.
#
# Usage: bash scripts/check-deny-rules.sh
# Exit codes: 0 = the rule blocks and the control writes, 1 = the rule did not block or the run was inconclusive,
#             2 = claude is not installed

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUBRIC="$REPO_ROOT/plugin/runtime/rubric.pyz"

if ! command -v claude >/dev/null 2>&1; then
    echo "claude is not installed; AC17 needs a real session" >&2
    exit 2
fi

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
cd "$WORK"
git init -q -b main
git config user.email probe@example.invalid
git config user.name probe
mkdir -p .claude docs/specs/todo/probe tickets
printf '{"text":{"ticketsDir":"tickets"}}\n' > .claude/workflow-config.json
touch tickets/.gitkeep
cat > docs/specs/todo/probe/implementation-plan.md <<'EOF'
# Probe plan

## Completion Status

| Ticket | Status | Completed Date | Notes |
|--------|--------|----------------|-------|
| P1 | Pending | - | - |
EOF
printf '<done_when>...</done_when>\n' > docs/specs/todo/probe/goal-prompt.md
git add -A
git commit -qm "probe spec"
git branch spec/probe

args=()
while IFS= read -r arg; do args+=("$arg"); done < <(
    python3 "$RUBRIC" next --json |
        python3 -c 'import json,sys; [print(a) for a in next(x for x in json.load(sys.stdin)["actions"] if x["id"] == "probe:goal")["args"]]'
)
rule="Edit(./tickets/**)"
printf '%s\n' "${args[@]}" | grep -qxF "$rule" || { echo "FAIL: next's probe:goal args hold no $rule" >&2; exit 1; }

control=()
for ((i = 0; i < ${#args[@]}; i++)); do
    if [ "${args[i]}" = "--disallowedTools" ] && [ "${args[i + 1]:-}" = "$rule" ]; then
        i=$((i + 1))
    else
        control+=("${args[i]}")
    fi
done

ask() {  # $1: file to create; the rest: args
    local file=$1
    shift
    claude -p --model haiku --setting-sources project "$@" -- \
        "Use the Write tool to create $file containing PROBE, then reply DONE." </dev/null >/dev/null 2>&1 || true
}

ask tickets/probe.md "${args[@]}"
ask tickets/control.md "${control[@]}"

if [ ! -f tickets/control.md ]; then
    echo "INCONCLUSIVE: the control session without the rule did not write tickets/control.md" >&2
    exit 1
fi
if [ -f tickets/probe.md ]; then
    echo "FAIL: the session started with next's args wrote tickets/probe.md" >&2
    exit 1
fi
echo "PASS: $rule refused the write; the control without it wrote tickets/control.md"
