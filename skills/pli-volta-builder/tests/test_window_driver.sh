#!/bin/bash
# CPU test of scripts/window_driver.sh with a fake "server" (a sleep process, healthy when pid.PORT names it) and a fake Xid counter
# (a file). Expected exit codes are the ones the driver's header defines; each case says why by hand.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
[[ ${TMPDIR:-} != *" "* ]] || export TMPDIR=/tmp   # the paths in a window.conf stand without quotes
D=$(mktemp -d)
trap 'kill $(cat "$D"/pid.* 2>/dev/null) 2>/dev/null; rm -rf "$D"' EXIT
unset PORT   # it would hide a command that is not told its port
DRV="$HERE/../scripts/window_driver.sh"
mkdir -p "$D/arms" "$D/logs"
echo 4 >"$D/xid"
cat >"$D/window.conf" <<EOF
LOG_DIR=$D/logs
ARMS_DIR=$D/arms
TEST_PORT=18001
SERVE_PORT=18000
XID_COUNT_CMD="cat $D/xid"
START_ARM_CMD="sleep 60 & echo \\\$! > $D/pid.\\\$PORT; wait"
STOP_ARM_CMD="kill \\\$(cat $D/pid.\\\$PORT); rm $D/pid.\\\$PORT"
START_SERVING_CMD="[ ! -e $D/flip ] || echo 5 > $D/xid; sleep 60 & echo \\\$! > $D/pid.\\\$PORT; wait"
STOP_SERVING_CMD="kill \\\$(cat $D/pid.\\\$PORT); rm $D/pid.\\\$PORT"
HEALTH_CMD="test -s $D/pid.\\\$PORT"
CARDS_EMPTY_CMD="true"
BOOT_TIMEOUT_S=5
SERVE_CONFIG_JSON=$D/c.json
SERVE_RECORD=$D/r.json
EOF
echo '{"settings": {"SLOTS": "4"}}' >"$D/c.json"
printf 'SWITCH_X=0\n' >"$D/arms/off.env"
printf '# boot checks\ngrep -q . %s/pid.$PORT\n' "$D" >"$D/arms/off.bootchecks"
printf 'ok\ttrue\n' >"$D/arms/off.lines"
printf 'SWITCH_X=1\n' >"$D/arms/bad.env"
printf 'false\n' >"$D/arms/bad.bootchecks"
printf 'ident\ttrue\nspeed\texit 3\n' >"$D/arms/inc.lines"
printf 'ident\texit 1\nspeed\texit 3\n' >"$D/arms/fail.lines"
printf '# nothing yet\n  \n' | tee "$D/arms/none.lines" >"$D/arms/none.bootchecks"; cp "$D/arms/off.env" "$D/arms/none.env"
printf 'ident\ttrue\nspeed   python3 speed.py\n' >"$D/arms/blank.lines"
printf 'ident\ttrue\nspeed\texit 1' >"$D/arms/open.lines"   # the last line has no end, as some editors leave it
printf 'remote\tcat\nspeed\texit 1\n' >"$D/arms/reads.lines"   # the first command reads its input, as ssh does
printf 'ident\ttrue\nspeed\texit 1\n' >"$D/arms/fail2.lines"
printf 'cat\nfalse\n' >"$D/arms/reads.bootchecks"; cp "$D/arms/off.env" "$D/arms/reads.env"
sed "s,^XID_COUNT_CMD=.*,XID_COUNT_CMD='cat >/dev/null; cat $D/xid'," "$D/window.conf" >"$D/reads.conf"

fails=0
expect() {  # expect WANT DESCRIPTION -- args
  local want=$1 what=$2; shift 3
  bash "$DRV" "${CONF:-$D/window.conf}" "$@" >"$D/out" 2>&1
  local got=$?
  if [ "$got" = "$want" ]; then echo "ok   $what: exit $got"; else echo "FAIL $what: exit $got, want $want"; cat "$D/out"; fails=$((fails+1)); fi
}
expect 0  "check passes on a complete configuration" -- w1 check off
expect 9  "an arm without its files is found before anything is stopped (9)" -- w1 check off variant
grep -v SERVE_RECORD "$D/window.conf" >"$D/noway.conf"
CONF="$D/noway.conf" expect 9 "so is a way back that nobody wrote down (9)" -- w1 check
expect 9  "unknown phase is a usage error" -- w1 nonsense
expect 0  "boot of arm off: health, one boot check" -- w1 boot off
expect 9  "the same arm is never booted twice in a window" -- w1 boot off
expect 9  "nothing is booted where something answers: it would be judged in the arm's place (9)" -- w1 boot bad
expect 0  "judge: one line PASS" -- w1 judge off
expect 0  "stoparm" -- w1 stoparm off
expect 30 "a failing boot check stops the arm's boot (30)" -- w1 boot bad
expect 0  "and the arm is stopped" -- w1 stoparm bad
expect 34 "a line that exits 3 is INCONCLUSIVE (34), not a pass" -- w1 judge inc
expect 33 "FAIL decides before INCONCLUSIVE (33)" -- w1 judge fail
expect 34 "a file without a line judges nothing (34)" -- w1 judge none
expect 34 "nor does a line without a command (34)" -- w1 judge blank
expect 33 "the last line counts without an end of line (33)" -- w1 judge open
expect 9  "without one boot check nothing is booted (9)" -- w1 boot none
expect 33 "a line that reads its input leaves the next one there (33)" -- w1 judge reads
CONF="$D/reads.conf" expect 33 "so does a count of card errors that reads (33)" -- w1 judge fail2
expect 30 "and a boot check that reads (30)" -- w1 boot reads
expect 0  "its arm is stopped" -- w1 stoparm reads
expect 36 "nothing serves without a record (36)" -- w1 servedefault
python3 "$HERE/../scripts/serving_record.py" write "$D/c.json" "$D/r.json" >/dev/null
expect 0  "with one the build serves" -- w1 servedefault
[ -s "$D/pid.18000" ] && [ ! -e "$D/pid.18001" ] && echo "ok   on the public port" || { echo "FAIL it does not serve on the public port"; fails=$((fails+1)); }
expect 9  "it is not started a second time (9)" -- w1 servedefault
expect 0  "stop ends what serves" -- w1 stop
[ ! -e "$D/pid.18000" ] && echo "ok   and nothing answers on the public port" || { echo "FAIL something still answers there"; fails=$((fails+1)); }
touch "$D/flip"
expect 14 "a card error while the build starts to serve (14)" -- w1 servedefault
rm "$D/flip"; echo 4 >"$D/xid"
expect 0  "and it is stopped" -- w1 stop
# Xid changes during a phase: the counter file changes before the judge's guard reads it
printf 'flip\techo 5 > %s/xid\n' "$D" >"$D/arms/xid.lines"
expect 14 "an Xid change ends the phase with 14" -- w1 judge xid
expect 14 "so does one that came between two phases (14)" -- w1 judge off
expect 0  "what follows goes on under a new tag" -- w2 check
echo 4 >"$D/xid"
lines=$(grep -c "^WIN-w1 " "$D/logs/w1/phases.log")
[ "$lines" = 29 ] && echo "ok   one phases.log line per phase ($lines)" || { echo "FAIL phases.log has $lines lines, want 29"; fails=$((fails+1)); }
echo none >"$D/xid"
expect 9 "a count that is no number is refused (9)" -- w2 check
# The template's own two commands, with programs that say what the real ones say: what cannot be seen must not look like a good answer.
mkdir "$D/bin"; printf '#!/bin/bash\ncat "%s/${0##*/}.says"\n' "$D" | tee "$D/bin/journalctl" >"$D/bin/nvidia-smi"; chmod +x "$D/bin/"*
says() {  # says WANT DESCRIPTION PROGRAM COMMAND TEXT : what the template's COMMAND prints and how it ends when PROGRAM says TEXT
  local got
  printf "$5" >"$D/$3.says"
  got=$(PATH="$D/bin:$PATH" bash -c 'source "$1"; bash -c "${!2}"' _ "$HERE/../templates/window.conf" "$4"; echo "exit $?")
  if [ "${got//$'\n'/ }" = "$1" ]; then echo "ok   $2: $1"; else echo "FAIL $2: ${got//$'\n'/ }, want $1"; fails=$((fails+1)); fi
}
says "2 exit 0" "two card errors in the log" journalctl XID_COUNT_CMD 'a\nNVRM: Xid (PCI): 31\nNVRM: Xid (PCI): 43\n'
says "0 exit 0" "a log without one" journalctl XID_COUNT_CMD 'a\nb\n'
says "exit 1" "a log that this user may not read" journalctl XID_COUNT_CMD ''
says "exit 0" "empty cards" nvidia-smi CARDS_EMPTY_CMD '0\n4\n'
says "exit 1" "one card in use" nvidia-smi CARDS_EMPTY_CMD '0\n30000\n'
says "exit 1" "no card to be seen" nvidia-smi CARDS_EMPTY_CMD ''
[ $fails = 0 ] && echo "window_driver test: PASS" || echo "window_driver test: $fails FAILED"
exit $fails
