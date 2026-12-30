#!/bin/bash
# check.sh [quick] [--deny FILE]
#   Is this repository fit to be pushed? Every tool's tests, the installer, the walk-through, links and file names, open marks, private
#   names. No card and no server, but git, tmux, gcc and pytest; about eight minutes, `quick` one.
#   --deny FILE   your own list of private names (hosts, people, paths, projects), one pattern a line. Keep it outside the repository.
#                 Without it only the general patterns are looked for (tokens, addresses, home folders, card identifiers, weights).
# Exit: 0 all right; 1 something failed.
set -uo pipefail
cd "$(dirname "$0")" || exit 1
quick=""; deny=()
while [ $# -gt 0 ]; do
  case "$1" in
    quick) quick=quick ;;
    --deny) deny=(--deny "${2:?a file}"); shift ;;
    *) sed -n '2,8s/^# \{0,1\}//p' "$0"; exit 2 ;;
  esac; shift
done
export PYTHONDONTWRITEBYTECODE=1
S=skills/pli-volta-builder; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; bad=0
step() { # name, command ...
  local name=$1; shift
  if "$@" >"$T/log" 2>&1; then echo "PASS $name: $(tail -1 "$T/log" | cut -c1-120)"; else echo "FAIL $name"; tail -40 "$T/log"; bad=$((bad + 1)); fi
}
step "the tools" bash $S/tests/run_all.sh $quick
step "the installer" bash tests/test_install.sh
step "the repository's pages" python3 tests/test_repository.py
# As a git hook starts it, with settings of somebody else; tests/run_all.sh does the same with the tools.
[ -n "$quick" ] || step "the walk-through" env GIT_DIR="$T/theirs" KEEP=1 FROZEN_DIR=/nowhere http_proxy=http://127.0.0.1:9 no_proxy=.example.org python3 examples/walkthrough.py
step "open marks" python3 $S/scripts/fill_page.py check README.md CHANGELOG.md CREDITS.md evals $S/SKILL.md $S/references
find . -name __pycache__ -type d -prune -exec rm -rf {} +
step "nothing private" python3 $S/scripts/boundary_check.py . "${deny[@]}"
[ $bad = 0 ] && echo "ALL PASS${deny:+ with your list of private names}" || echo "$bad FAILED"
exit $((bad > 0))
