#!/bin/bash
# Runs every tool's own test and the longer tests beside this file. No card, no server, nothing outside a temporary folder. Needs bash and
# Python 3.10 or later. Five of the tests need git, suite.py's needs pytest too, the window's needs curl, the probe's a g++ of version 11 or later
# and the nvcc of CUDA 12: without them they are skipped, loudly. About five minutes; `quick` leaves out the longer ones (about 40 seconds).
#   run_all.sh [quick]
set -u
unset CDPATH ${!GIT_*}   # a git hook that starts this hands on where its repository lies
HERE=$(cd "$(dirname "$0")" && pwd)
S="$HERE/../scripts"; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
export PYTHONDONTWRITEBYTECODE=1
fails=0; skipped=0
run() { # name, command ...
  local name=$1; shift
  if "$@" >"$T/log" 2>&1; then echo "PASS $name"; else echo "FAIL $name"; cat "$T/log"; fails=$((fails + 1)); fi
}
skip() { # what is missing, the tests that need it ...
  local what=$1; shift
  echo "SKIPPED $*: no $what here"; skipped=$((skipped + $#))
}
git=1; command -v git >/dev/null || { git=0; skip git campaign take_delivery frozen_test suite template_files; }
# Every test runs with somebody else's settings: a git that signs each commit and cannot, as from a hook of a repository of theirs, and
# pytest and Python with habits of their own. A test or a tool that such a setting reaches fails here, not on a stranger's machine.
printf '[commit]\n\tgpgsign = true\n[gpg]\n\tprogram = /bin/false\n' >"$T/gitconfig"
[ $git = 0 ] || git init -q --bare "$T/theirs"
export GIT_CONFIG_GLOBAL="$T/gitconfig" GIT_DIR="$T/theirs" GIT_INDEX_FILE="$T/theirs/index" PYTEST_ADDOPTS="-v --color=yes" PYTHONSAFEPATH=1
for s in cards launch_queue switches make_broken fill_page hill_climb identity_judge closeness_judge kernel_judge speed_band log_patterns serving_record mem_sampler timebudget_parse boundary_check; do
  run "$s" python3 "$S/$s.py" --self-test
done
if [ $git = 1 ]; then
  run campaign python3 "$S/campaign.py" --self-test
  run take_delivery python3 "$S/take_delivery.py" --self-test
  run frozen_test bash "$S/frozen_test.sh" --self-test
  if python3 -c 'import pytest' 2>/dev/null; then run suite python3 "$S/suite.py" --self-test; else skip pytest suite; fi
  run template_files python3 "$HERE/test_templates.py" Files
  run "nothing was written into the repository they were started from" test "$(git for-each-ref 2>&1; echo "exit $?")" = "exit 0"
fi
run kernel_judge_cases python3 "$HERE/test_kernel_judge.py"
run upstream python3 "$HERE/test_upstream.py"
run pages python3 "$HERE/test_pages.py"
run template_settings python3 "$S/campaign.py" check "$HERE/../templates/campaign.json"
run template_switches python3 "$S/switches.py" check "$HERE/../templates/switches.json"
if [ "${1:-}" != quick ]; then
  run bench python3 "$HERE/test_bench.py"
  run server_checks python3 "$HERE/test_server_checks.py"
  run window_driver bash "$HERE/test_window_driver.sh"
  if command -v curl >/dev/null; then run template_window python3 "$HERE/test_templates.py" Window; else skip curl template_window; fi
  run cards_door python3 "$HERE/test_cards.py"
  run rounds python3 "$HERE/test_rounds.py"
  if [ "$(g++ -dumpversion 2>/dev/null | cut -d. -f1)" -ge 11 ] 2>/dev/null; then run probe_on_a_processor python3 "$HERE/test_probe.py" Processor; else skip "g++ 11" probe_on_a_processor; fi
  if nvcc --version 2>/dev/null | grep -q "release 12\."; then run probe_for_sm_70 python3 "$HERE/test_probe.py" MachineCode; else skip "nvcc 12" probe_for_sm_70; fi
fi
[ $fails = 0 ] && echo "ALL PASS$([ $skipped = 0 ] || echo ", $skipped skipped")" || echo "$fails FAILED"
exit $((fails > 0))
