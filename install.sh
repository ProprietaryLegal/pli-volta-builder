#!/bin/bash
# install.sh [--claude] [--codex] [--both] [--update] [--check] [--force] [--dry-run] [--test]
#
#   --claude   Claude Code   ${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/pli-volta-builder/
#   --codex    Codex CLI     ${CODEX_HOME:-$HOME/.codex}/skills/pli-volta-builder/        --both: these two
#   --update   bring every copy that stands in these two places to this version; never makes a new one
#   --check    changes nothing: is each copy the same as this clone? Prints its fingerprint, so that several machines can be compared
#   --force    replace also what this script did not write, or what was changed by hand since (the old folder is kept, see below)
#   --dry-run  say what would be written
#   --test     run the skill's own tests from the installed copy (no card needed, about three minutes): after an installation when given with
#              --claude, --codex, --both or --update, else of every copy that stands there; alone it writes nothing
#
# Both agents read the same layout: a folder named after the skill holding SKILL.md (YAML front matter `name` and `description`) and the files
# it loads on demand. Codex also reads agents/openai.yaml; Claude Code ignores that folder. So one source serves both, copied as it is.
# A copy of the same content is left alone. The copy carries a mark (.pli-volta-builder-install) with version and fingerprint: the sha256 over
# the names and contents of all its files. A folder without the mark, a symlink, or a copy edited by hand is refused unless --force is given;
# then the old one goes to ${XDG_STATE_HOME:-$HOME/.local/state}/pli-volta-builder/, never lost and never loaded as a second skill.
# A copy from before 0.3.0 has a mark without a fingerprint, so nobody can tell whether it was changed: it is replaced and kept there too.
# Exit: 0 done, or everything the same; 1 something was refused, differs, is missing or failed its tests; 2 usage; 9 not run from a clone.
set -euo pipefail

NAME=pli-volta-builder
MARK=.pli-volta-builder-install
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
SRC="$HERE/skills/$NAME"
[ -f "$SRC/SKILL.md" ] || { echo "REFUSED: $SRC/SKILL.md not found (run this from a clone of the repository)"; exit 9; }

usage() { awk 'NR > 1 { if (!/^#/) exit; sub(/^# ?/, ""); print }' "$0"; exit 2; }
want_claude=0; want_codex=0; update=0; check=0; force=0; dry=0; test=0
[ $# -gt 0 ] || usage
for a in "$@"; do
  case "$a" in
    --claude) want_claude=1 ;;
    --codex) want_codex=1 ;;
    --both) want_claude=1; want_codex=1 ;;
    --update) update=1 ;;
    --check) check=1 ;;
    --force) force=1 ;;
    --dry-run) dry=1 ;;
    --test) test=1 ;;
    *) echo "unknown option $a"; usage ;;
  esac
done
[ $((want_claude + want_codex + update + check + test)) -gt 0 ] || { echo "say --claude, --codex, --both, --update, --check or --test"; exit 2; }
named=$((want_claude + want_codex))
if [ $named = 0 ]; then want_claude=1; want_codex=1; fi      # --update, --check and --test alone look at both places
writes=1; if [ $check = 1 ] || [ $((named + update)) = 0 ]; then writes=0; fi

sha() { if command -v sha256sum >/dev/null; then sha256sum "$@"; else shasum -a 256 "$@"; fi; }
print_of() { # the fingerprint of a skill folder: names and contents, without the mark and Python's caches
  (cd "$1" && find . -type f ! -name "$MARK" ! -name '*.pyc' ! -path '*/__pycache__/*' -print | LC_ALL=C sort | while IFS= read -r f; do sha "$f"; done | sha | cut -c1-16)
}
marked() { sed -n "s/^$1 //p" "$2/$MARK" 2>/dev/null | head -1; }

VERSION=$(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' "$HERE/.claude-plugin/plugin.json" | head -1)
COMMIT=$(git -C "$HERE" rev-parse --short HEAD 2>/dev/null || echo "no git")
[ -z "$(git -C "$HERE" status --porcelain -- "skills/$NAME" 2>/dev/null)" ] || COMMIT="$COMMIT with changes"
MINE=$(print_of "$SRC")

look() { # look AGENT DEST: one line; 0 the same, 1 not the same, 2 not there
  local agent=$1 dest=$2 its
  if [ ! -f "$dest/SKILL.md" ]; then echo "NOT THERE ($agent): $dest"; return 2; fi
  its=$(print_of "$dest")
  if [ "$its" = "$MINE" ]; then echo "SAME $its ($agent): $dest"; return 0; fi
  if [ ! -f "$dest/$MARK" ]; then echo "DIFFERENT $its ($agent): $dest was not written by this script"
  elif [ -n "$(marked fingerprint "$dest")" ] && [ "$(marked fingerprint "$dest")" != "$its" ]; then echo "CHANGED BY HAND $its ($agent): $dest, installed as $(marked version "$dest")"
  else echo "ANOTHER VERSION $its ($agent): $dest holds $(marked version "$dest" | grep . || echo "a version from before 0.3.0")"; fi
  return 1
}

put() { # put AGENT DEST
  local agent=$1 dest=$2 parent old="" unsure="" tmp
  if [ $update = 1 ] && [ $named = 0 ] && [ ! -e "$dest" ] && [ ! -L "$dest" ]; then echo "NOT THERE ($agent): nothing to update"; return 0; fi
  if [ -L "$dest" ]; then old="a symlink to $(readlink "$dest")"
  elif [ -d "$dest" ]; then
    if [ "$(print_of "$dest")" = "$MINE" ] && [ -f "$dest/$MARK" ]; then echo "UNCHANGED $MINE ($agent): $dest"; return 0; fi
    if [ ! -f "$dest/$MARK" ]; then [ "$(print_of "$dest")" = "$MINE" ] || old="a folder this script did not write (copied by hand, or another skill of this name)"
    elif [ -z "$(marked fingerprint "$dest")" ]; then unsure=1
    elif [ "$(marked fingerprint "$dest")" != "$(print_of "$dest")" ]; then old="a copy that was changed by hand"; fi
  elif [ -e "$dest" ]; then old="not a folder"; fi
  if [ -n "$old" ] && [ $force = 0 ]; then echo "REFUSED ($agent): $dest is $old; --force replaces it and keeps the old one"; return 1; fi
  if [ $dry = 1 ]; then echo "WOULD WRITE $MINE ($agent): $dest, version $VERSION ($COMMIT)${old:+, in place of $old}"; return 0; fi
  parent=$(dirname "$dest"); mkdir -p "$parent"
  tmp="$parent/.$NAME.new.$$"; rm -rf "$tmp"
  cp -R "$SRC" "$tmp"
  find "$tmp" -name __pycache__ -type d -prune -exec rm -rf {} +
  printf 'version %s (%s)\nfingerprint %s\ninstalled %s by install.sh\n' "$VERSION" "$COMMIT" "$MINE" "$(date -u +%FT%TZ)" >"$tmp/$MARK"
  if [ -n "$old$unsure" ]; then
    local keep="${XDG_STATE_HOME:-$HOME/.local/state}/$NAME/$(basename "$(dirname "$parent")")-$(date -u +%Y%m%dT%H%M%SZ)"
    mkdir -p "$(dirname "$keep")"; mv "$dest" "$keep"; echo "KEPT ($agent): what was there is in $keep"
  else rm -rf "$dest"; fi
  mv "$tmp" "$dest"
  [ "$(print_of "$dest")" = "$MINE" ] || { echo "FAILED ($agent): $dest does not hold what was copied"; return 1; }
  echo "WROTE $MINE ($agent): $dest, version $VERSION ($COMMIT)"
}

try() { # try AGENT DEST: the tests of the copy that stands there; all their words when one fails
  local agent=$1 dest=$2 words
  [ -f "$dest/tests/run_all.sh" ] || { echo "NOT TESTED ($agent): $dest has no tests"; return 1; }
  if words=$(bash "$dest/tests/run_all.sh" 2>&1); then echo "TESTED ($agent): $(tail -1 <<<"$words")"
  else echo "$words"; echo "ITS TESTS FAILED ($agent): $dest"; return 1; fi
}

rc=0; seen=0
place() { # place AGENT DEST: does what was asked with one of the two places
  local r=0
  if [ $writes = 1 ]; then put "$@" || { rc=1; return 0; }
  else
    if [ $check = 1 ]; then look "$@" || r=$?; elif [ ! -f "$2/SKILL.md" ]; then r=2; fi
    [ $r = 2 ] || seen=1
    if [ $r = 1 ] || { [ $r = 2 ] && [ $named -gt 0 ]; }; then rc=1; fi
  fi
  if [ $test = 1 ] && [ $dry = 0 ] && [ -f "$2/SKILL.md" ]; then try "$@" || rc=1; fi
}
[ $check = 0 ] || echo "this clone: version $VERSION ($COMMIT), fingerprint $MINE"
[ $want_claude = 0 ] || place "Claude Code" "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/$NAME"
[ $want_codex = 0 ] || place "Codex" "${CODEX_HOME:-$HOME/.codex}/skills/$NAME"
if [ $writes = 0 ]; then [ $seen = 1 ] || { echo "no copy is installed for this user"; rc=1; }
elif [ $rc = 0 ] && [ $dry = 0 ]; then echo "Done. Start a new Claude Code or Codex session to load the skill (Codex: \$$NAME, or let it trigger)."; fi
exit $rc
