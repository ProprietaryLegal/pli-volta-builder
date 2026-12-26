#!/bin/bash
# Runs every tool's own test and the longer tests beside this file. No card, no server, nothing outside a temporary folder. Needs bash,
# Python 3.10 or later and git; suite.py's test also needs pytest and is skipped, loudly, without it. About three minutes; `quick` leaves out
# the longer ones (about 20 seconds).
#   run_all.sh [quick]
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
S="$HERE/../scripts"; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
export PYTHONDONTWRITEBYTECODE=1
fails=0; skipped=0
run() { # name, command ...
  local name=$1; shift
  if "$@" >"$T/log" 2>&1; then echo "PASS $name"; else echo "FAIL $name"; cat "$T/log"; fails=$((fails + 1)); fi
}
for s in campaign cards launch_queue switches take_delivery make_broken fill_page hill_climb identity_judge closeness_judge kernel_judge speed_band log_patterns serving_record mem_sampler timebudget_parse boundary_check; do
  run "$s" python3 "$S/$s.py" --self-test
done
if python3 -c 'import pytest' 2>/dev/null; then run suite python3 "$S/suite.py" --self-test; else echo "SKIPPED suite: no pytest here"; skipped=$((skipped + 1)); fi
run frozen_test bash "$S/frozen_test.sh" --self-test
run pages python3 "$HERE/test_pages.py"
run template_settings python3 "$S/campaign.py" check "$HERE/../templates/campaign.json"
run template_switches python3 "$S/switches.py" check "$HERE/../templates/switches.json"
if [ "${1:-}" != quick ]; then
  run bench python3 "$HERE/test_bench.py"
  run server_checks python3 "$HERE/test_server_checks.py"
  run window_driver bash "$HERE/test_window_driver.sh"
  run cards_door python3 "$HERE/test_cards.py"
fi
[ $fails = 0 ] && echo "ALL PASS$([ $skipped = 0 ] || echo ", $skipped skipped")" || echo "$fails FAILED"
exit $((fails > 0))
