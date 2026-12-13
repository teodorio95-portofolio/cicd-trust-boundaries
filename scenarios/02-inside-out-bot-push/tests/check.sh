#!/usr/bin/env bash
set -euo pipefail

scenario_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
scanner=(uvx --no-config zizmor==1.33.1 --offline --min-severity medium --strict-collection --no-config --no-ignores)

status=0
findings=$("${scanner[@]}" --format json "$scenario_dir"/vulnerable/*.yml) || status=$?
if [[ $status == 0 ]] || ! jq -e '
  [.[] | [.ident, .determinations.severity]] | sort
    == [["artipacked", "Medium"], ["template-injection", "High"]]
' <<< "$findings" >/dev/null; then
  printf 'Expected artipacked (medium) + template-injection (high), got exit %s.\n%s\n' \
    "$status" "$findings" >&2
  exit 1
fi
printf 'PASS vulnerable: artipacked (medium), template-injection (high), zizmor exit %s\n' "$status"

"${scanner[@]}" "$scenario_dir"/hardened/*.yml
printf 'PASS hardened: zizmor exit 0, no ignores\n'

actionlint -config-file /dev/null "$scenario_dir"/hardened/*.yml
printf 'PASS hardened: actionlint exit 0\n'

jq -e '.bypass_actors == [] and ([.rules[].type] | index("pull_request") != null)' \
  "$scenario_dir/hardened/ruleset-main.json" >/dev/null
printf 'PASS hardened: ruleset has no bypass actors and requires a pull request\n'
