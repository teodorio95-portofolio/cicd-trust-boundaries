#!/usr/bin/env bash
set -euo pipefail

scenario_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
scanner=(uvx --no-config zizmor==1.33.1 --offline --min-severity medium --strict-collection)

status=0
findings=$("${scanner[@]}" --no-config --no-ignores --format json "$scenario_dir"/vulnerable/*.yml) || status=$?
if [[ $status != 14 ]] || ! jq -e '
  map([.ident, .determinations.severity]) == [["dangerous-triggers", "High"]]
' <<< "$findings" >/dev/null; then
  printf 'Expected one high dangerous-triggers finding and zizmor exit 14, got exit %s.\n%s\n' \
    "$status" "$findings" >&2
  exit 1
fi
printf 'PASS vulnerable: dangerous-triggers (high), zizmor exit %s\n' "$status"

"${scanner[@]}" --config "$scenario_dir/tests/zizmor.yml" "$scenario_dir"/hardened/*.yml
printf 'PASS hardened: zizmor exit 0 with the fixture-scoped workflow_run exception\n'

actionlint -config-file /dev/null "$scenario_dir"/hardened/*.yml
printf 'PASS hardened: actionlint exit 0\n'
