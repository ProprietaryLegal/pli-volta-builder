#!/bin/bash
# frozen_test.sh REPO COMMIT -- COMMAND ...
#   Runs COMMAND in a worktree of its own that holds COMMIT as it stands, so that a merge in the meantime cannot change the files under a
#   running test. COMMIT may be HEAD. The worktree lies under $FROZEN_DIR (default: the folder for temporary files) and goes away
#   afterwards; with KEEP=1 it stays. Libraries that are built and not in git are not there: let COMMAND put them in place.
#   COMMAND sees no card (CUDA_VISIBLE_DEVICES is empty): a processor test that reaches a card by mistake can stop somebody else's
#   program there. A test on cards goes through the door inside it: frozen_test.sh REPO COMMIT -- cards.py run ... -- PROGRAM
#   Exit: that of COMMAND; 2 usage, or there is no git here.
#   frozen_test.sh --self-test
set -uo pipefail
with_git() { command -v git >/dev/null || { echo "frozen_test.sh needs git, and there is none here" >&2; exit 2; }; }
if [ "${1:-}" = --self-test ]; then
  with_git
  me=$(realpath "$0"); t=$(mktemp -d) && trap 'rm -rf "$t"' EXIT
  # git without the settings of whoever runs this (a signature on every commit, hooks), and in no repository but the test's own
  unset ${!GIT_*}
  export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.org GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.org
  git init -q "$t/r" && cd "$t/r" && echo old > f && git add f && git commit -qm one || exit 1
  # While the test runs, the file in the repository changes; the test must still read the old one, and nothing may stay behind.
  out=$(KEEP=0 FROZEN_DIR=$t bash "$me" "$t/r" HEAD -- bash -c 'echo new > "$1"/f; sleep 0.1; cat f; echo "cards:${CUDA_VISIBLE_DEVICES-all}:"; exit 3' _ "$t/r" 2>/dev/null); rc=$?
  left=$(git worktree list | wc -l)
  none=$(PATH='' "$BASH" "$me" "$t/r" HEAD -- true 2>&1); [ $? = 2 ] && [ "$none" = "frozen_test.sh needs git, and there is none here" ] || { echo "frozen_test self-test: FAILED (without git: $none)"; exit 1; }
  if [ "$rc" = 3 ] && grep -qx old <<< "$out" && grep -qx cards:: <<< "$out" && [ "$left" = 1 ]; then echo "frozen_test self-test: PASS"; exit 0; fi
  echo "frozen_test self-test: FAILED (exit $rc, read: $out, worktrees: $left)"; exit 1
fi
if [ $# -lt 4 ] || [ "$3" != -- ]; then sed -n '2,10s/^# \{0,1\}//p' "$0"; exit 2; fi
with_git
repo=$1; commit=$(git -C "$repo" rev-parse --verify -q "$2^{commit}") || { echo "no commit $2 in $repo"; exit 2; }; shift 3
base=$(mktemp -d "${FROZEN_DIR:-${TMPDIR:-/tmp}}/frozen-XXXXXX") || exit 2
git -C "$repo" worktree add -q --detach "$base/tree" "$commit" || { rmdir "$base"; exit 2; }
echo "frozen: $(git -C "$repo" log --oneline -1 "$commit")" >&2
(cd "$base/tree" && CUDA_VISIBLE_DEVICES='' exec "$@"); rc=$?
if [ "${KEEP:-0}" = 1 ]; then echo "kept: $base/tree" >&2; else git -C "$repo" worktree remove --force "$base/tree" && rmdir "$base"; fi
echo "exit $rc on ${commit:0:10}" >&2
exit $rc
