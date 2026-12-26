#!/bin/bash
# frozen_test.sh REPO COMMIT -- COMMAND ...
#   Runs COMMAND in a worktree of its own that holds COMMIT as it stands, so that a merge in the meantime cannot change the files under a
#   running test. COMMIT may be HEAD. The worktree lies under $FROZEN_DIR (default: the folder for temporary files) and goes away
#   afterwards; with KEEP=1 it stays. Libraries that are built and not in git are not there: let COMMAND put them in place.
#   COMMAND sees no card (CUDA_VISIBLE_DEVICES is empty): a processor test that reaches a card by mistake can stop somebody else's
#   program there. A test on cards goes through the door inside it: frozen_test.sh REPO COMMIT -- cards.py run ... -- PROGRAM
#   Exit: that of COMMAND; 2 usage.
#   frozen_test.sh --self-test
set -uo pipefail
me=$(realpath "$0")
if [ "${1:-}" = --self-test ]; then
  t=$(mktemp -d) && trap 'rm -rf "$t"' EXIT
  git init -q "$t/r" && cd "$t/r" && echo old > f && git add f && git -c user.name=t -c user.email=t@example.org commit -qm one || exit 1
  # While the test runs, the file in the repository changes; the test must still read the old one, and nothing may stay behind.
  out=$(FROZEN_DIR=$t bash "$me" "$t/r" HEAD -- bash -c 'echo new > "$1"/f; sleep 0.1; cat f; echo "cards:${CUDA_VISIBLE_DEVICES-all}:"; exit 3' _ "$t/r" 2>/dev/null); rc=$?
  left=$(git worktree list | wc -l)
  if [ "$rc" = 3 ] && grep -qx old <<< "$out" && grep -qx cards:: <<< "$out" && [ "$left" = 1 ]; then echo "frozen_test self-test: PASS"; exit 0; fi
  echo "frozen_test self-test: FAILED (exit $rc, read: $out, worktrees: $left)"; exit 1
fi
if [ $# -lt 4 ] || [ "$3" != -- ]; then sed -n '2,10s/^# \{0,1\}//p' "$0"; exit 2; fi
repo=$1; commit=$(git -C "$repo" rev-parse --verify -q "$2^{commit}") || { echo "no commit $2 in $repo"; exit 2; }; shift 3
base=$(mktemp -d "${FROZEN_DIR:-${TMPDIR:-/tmp}}/frozen-XXXXXX") || exit 2
git -C "$repo" worktree add -q --detach "$base/tree" "$commit" || { rmdir "$base"; exit 2; }
echo "frozen: $(git -C "$repo" log --oneline -1 "$commit")" >&2
(cd "$base/tree" && CUDA_VISIBLE_DEVICES='' exec "$@"); rc=$?
if [ "${KEEP:-0}" = 1 ]; then echo "kept: $base/tree" >&2; else git -C "$repo" worktree remove --force "$base/tree" && rmdir "$base"; fi
echo "exit $rc on ${commit:0:10}" >&2
exit $rc
