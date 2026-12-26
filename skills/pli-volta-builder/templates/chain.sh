#!/bin/bash
# chain_<name>.sh TAG : one window. Stop what serves, run the arms in order (one change per boot, `off` first), return
# by the pair rule. The LAST LINE always says what serves, or exactly what does NOT serve and which commands may follow
# on the owner's word. No retries; an arm that fails is stopped and the chain goes on to the next arm and the way back.
set -u
TAG=${1:?TAG}
ARMS=${ARMS:-"off variantA variantB"}
results=""
last() { echo "CHAIN $TAG $1 $(date -u +%FT%TZ)"; exit "${2:-0}"; }
xid() { [ "$1" != 14 ] || last "Xid count changed $2: nothing more stopped or started; report to the owner; arms so far:${results:- none}" 14; }
cd /path/to/build || last "REFUSED: no folder of the build; nothing done" 9   # the arms' lines find tools/, accepted/, receipts/ from here
D="bash window/window_driver.sh window.conf $TAG"
# shellcheck disable=SC2086  # ARMS is a list
$D check $ARMS || last "REFUSED: check failed; nothing done" 9
$D stop; rc=$?; xid $rc "at the stop of what served"
[ $rc = 0 ] || last "STOPPED at stop (exit $rc): what served may still run, look first; next, on the owner's word: $D stop, $D servedefault" 20
for A in $ARMS; do
  $D boot "$A"; rc=$?; xid $rc "during the boot of $A"
  if [ $rc = 0 ]; then $D judge "$A"; rc=$?; xid $rc "during $A"; fi
  results="$results $A=$rc"
  $D stoparm "$A"; stopped=$?; xid $stopped "while $A was stopped"
  [ $stopped = 0 ] || last "STOPPED: arm $A did not stop, or a card is not empty; NOTHING SERVES on the public port; arms:$results" 20
  [ "$A" = off ] && [ $rc != 0 ] && { results="$results (off failed: the remaining arms have no reference)"; break; }
done
$D servestate || last "DONE arms:$results; the serving record is STALE: run the full check on the test port, then servedefault; NOTHING SERVES" 36
$D servedefault; rc=$?; xid $rc "during the serving boot"
[ $rc = 0 ] || last "DONE arms:$results; NOT SERVING: the serving boot failed (exit $rc) and its process may still run: $D stop; then, on the owner's word: the fallback" 30
last "DONE arms:$results (0 PASS, 33 FAIL, 34 INCONCLUSIVE, 30 boot, 9 not begun); THE BUILD SERVES on its public port"
