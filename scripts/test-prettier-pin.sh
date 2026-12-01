#!/usr/bin/env bash
#
# Test that the prettier pre-commit hook pins the same prettier version that
# site/package-lock.json resolves. The site's version comes from the handbook,
# so a handbook update that bumps it fails here until the hook is bumped too.
#
# Usage: bash scripts/test-prettier-pin.sh
# Exit codes: 0 = versions match, 1 = mismatch or a version could not be read

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG="$ROOT/.pre-commit-config.yaml"
LOCK="$ROOT/site/package-lock.json"

hook_version="$(sed -n 's/^[[:space:]]*-[[:space:]]*prettier@\([^[:space:]]*\)[[:space:]]*$/\1/p' "$CONFIG")"
lock_version="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["packages"]["node_modules/prettier"]["version"])' "$LOCK")"

if [ -z "$hook_version" ] || [ "$(printf '%s\n' "$hook_version" | wc -l)" -ne 1 ]; then
    echo "  FAIL: expected one prettier@<version> pin in .pre-commit-config.yaml, found: ${hook_version:-none}"
    exit 1
fi

if [ "$hook_version" = "$lock_version" ]; then
    echo "  PASS: the prettier hook and site/package-lock.json both use prettier $lock_version"
    exit 0
fi

echo "  FAIL: the prettier hook pins $hook_version but site/package-lock.json resolves $lock_version"
echo "        Set additional_dependencies in .pre-commit-config.yaml to prettier@$lock_version"
exit 1
