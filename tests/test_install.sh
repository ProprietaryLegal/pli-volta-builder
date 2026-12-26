#!/bin/bash
# install.sh in made-up homes: a first installation, the same again, an update, a copy changed by hand, a folder of somebody else, --check.
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
export HOME=$T/home CLAUDE_CONFIG_DIR=$T/claude CODEX_HOME=$T/codex XDG_STATE_HOME=$T/kept PYTHONDONTWRITEBYTECODE=1
mkdir -p "$HOME"
R=$T/clone; mkdir "$R"; cp -R "$ROOT/install.sh" "$ROOT/.claude-plugin" "$ROOT/skills" "$R/"
C=$CLAUDE_CONFIG_DIR/skills/pli-volta-builder; X=$CODEX_HOME/skills/pli-volta-builder
bad=0
ok() { # NAME WANTED-EXIT WANTED-WORDS ARGUMENTS...
  local name=$1 want=$2 words=$3 got=0; shift 3
  "$R/install.sh" "$@" >"$T/out" 2>&1 || got=$?
  if [ $got = "$want" ] && grep -q -- "$words" "$T/out"; then echo "ok   $name"; else echo "FAIL $name: exit $got, wanted $want and '$words'"; cat "$T/out"; bad=1; fi
}
yes() { local name=$1; shift; if "$@"; then echo "ok   $name"; else echo "FAIL $name"; bad=1; fi; }
ok "no option is usage"                         2 "--claude" 
yes "and usage shows words, no code" bash -c '! "$1" | grep -qE "^(set|NAME|MARK|HERE)[ =]"' _ "$R/install.sh"
ok "nothing is there yet"                       1 "no copy is installed" --check
ok "nor anything to test"                       1 "no copy is installed" --test
ok "an update never makes a first copy"         0 "nothing to update" --update
yes "and it did not" test ! -e "$C"
ok "a dry run says what it would do"            0 "WOULD WRITE" --both --dry-run
yes "and writes nothing" test ! -e "$C"
ok "first installation"                         0 "WROTE" --both
yes "both places hold the skill" test -f "$C/SKILL.md" -a -f "$X/SKILL.md" -a -x "$C/tests/run_all.sh"
ok "the check says the same for both"           0 "SAME .*Codex" --check
ok "again: nothing to do"                       0 "UNCHANGED" --both
before=$("$R/install.sh" --check | sed -n 's/^SAME \([0-9a-f]*\) (Claude.*/\1/p')
echo "one more line" >>"$R/skills/pli-volta-builder/references/lessons.md"
ok "a newer clone sees an older copy"           1 "ANOTHER VERSION" --check --claude
ok "the update brings both"                     0 "WROTE .*Codex" --update
yes "with the new content" cmp -s "$R/skills/pli-volta-builder/references/lessons.md" "$C/references/lessons.md"
after=$("$R/install.sh" --check | sed -n 's/^SAME \([0-9a-f]*\) (Claude.*/\1/p')
yes "and another fingerprint" test -n "$before" -a -n "$after" -a "$before" != "$after"
echo "mine" >>"$C/SKILL.md"
ok "a copy changed by hand is seen"             1 "CHANGED BY HAND" --check --claude
ok "and not overwritten"                        1 "changed by hand" --update
yes "really not" grep -q '^mine$' "$C/SKILL.md"
ok "with --force it is replaced"                0 "KEPT" --claude --force
yes "and the old one is kept" grep -rq '^mine$' "$T/kept/pli-volta-builder"
rm -rf "$X"; mkdir -p "$X"; echo "another skill" >"$X/SKILL.md"
ok "another skill of this name is refused"      1 "did not write" --codex
rm -rf "$X"; ln -s "$R/skills/pli-volta-builder" "$X"
ok "a symlink is refused"                       1 "symlink" --codex
mkdir -p "$C/scripts/__pycache__"; touch "$C/scripts/__pycache__/x.pyc"
ok "Python's caches are no change"              0 "SAME" --check --claude
printf 'installed 2026-01-01T00:00:00Z from /x version abc by install.sh\n' >"$C/.pli-volta-builder-install"; echo old >>"$C/SKILL.md"
ok "a copy with the mark of an older installer" 1 "before 0.3.0" --check --claude
ok "is brought up to date"                      0 "WROTE" --claude
yes "and kept: nobody can tell whether it was changed" grep -rq '^old$' "$T/kept/pli-volta-builder"
# Whether the copy's own tests are run. They take minutes, so a short stand-in takes their place here; check.sh runs the real ones.
rm "$X"; own=$R/skills/pli-volta-builder/tests/run_all.sh
printf '#!/bin/bash\necho "PASS one, from $0"\necho "ALL PASS"\n' >"$own"
ok "a new copy is tested when asked"            0 "TESTED (Claude Code): ALL PASS" --claude --test
ok "an unchanged one too"                       0 "TESTED (Claude Code): ALL PASS" --claude --test
ok "--test alone tests what is installed"       0 "TESTED (Claude Code): ALL PASS" --test
yes "and installs nothing" test ! -e "$X"
ok "a dry run tests nothing"                    0 "UNCHANGED" --claude --test --dry-run
yes "really nothing" bash -c '! grep -q TESTED "$1"' _ "$T/out"
printf '#!/bin/bash\necho "FAIL one, from $0"\necho "1 FAILED"\nexit 1\n' >"$own"
ok "a copy that fails its tests is not done"    1 "FAIL one, from $C/tests/run_all.sh" --claude --test
[ $bad = 0 ] && echo "ALL PASS" || echo "FAILED"
exit $bad
