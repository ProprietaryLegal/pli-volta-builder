#!/usr/bin/env python3
"""rounds.py PLACE --hours H [--rounds N] [--in WORKTREE] -- COMMAND ... : a long job in rounds, every round a fresh session of an agent.

A session that has worked for hours carries everything it ever read, and grows slow and stubborn; a fresh one that finds all that matters on the
disk goes on better (references/kernel-building.md, "A long job"). This program begins the next session when one has ended. In a campaign
`lanes.py start NAME --hours H` begins it, in a terminal that stays; alone it is for a job without a campaign's settings.

PLACE    the job's folder: BRIEF.md says what to do and when to stop, PROGRESS.md where the work stands
COMMAND  begins ONE session of your agent, which reads its order from standard input, works and ends. Its price and its rights are your choice.
         Nobody is there to be asked, so the command itself allows what the job needs: to write in the worktree AND in PLACE, to compile, to
         test, to commit:
           rounds.py lanes/gate --hours 8 --in worktrees/gate -- claude -p --add-dir "$PWD/lanes/gate" --permission-mode acceptEdits
               --allowedTools "Bash(nvcc *) Bash(python3 *) Bash(git *)"
         Codex: codex exec --sandbox danger-full-access -      (in its narrower sandbox a session sees no card and can commit nothing)
--hours  how long all rounds together may take; there is none by default, for every hour costs. --rounds: not more rounds than this
--in     where the session works; without it in PLACE

What a session began ends with it, also what it sent into the background, except its runs at the door (`cards.py run`): those have a limit of
their own. When the hours are over, or this program is told to end (kill, Ctrl-C, its terminal closed), the running session ends too; `kill -9`
reaches only COMMAND itself. Not seen, and so not ended, is what a session handed to a server that was there before: tmux, docker, another
machine. (Claude Code itself stays open while something runs that it began in the background with its own tool, and stops that after ten minutes,
or after the `timeout` it gave, two hours at most. So a long run at the door needs that `timeout`.)

It ends, and its last line says how:
  0   FINISHED      a session wrote the file STOP into PLACE: its first line is the reason
  75  NOT FINISHED  the hours or the rounds are used up, or it was told to end; or a session wrote WAITS, because somebody else must do something
                    first: its first line says what. Everything is on the disk: the same command goes on
  1   BROKEN OFF    a session ended with an error, or wrote nothing into PROGRESS.md, so that the next would begin where it began, or lost that
                    page or the order. Read why; in the first round it is most often a right that COMMAND did not give
  9   REFUSED       no order, no page to go on from, no such COMMAND or folder, or somebody is at work here already
Each round's order, its words and PROGRESS.md as it was before lie in PLACE/rounds/NNN/, a line for each in PLACE/rounds/LEDGER.tsv. Start it in
the background or in a terminal that stays. Linux only. Its test: tests/test_rounds.py.
"""
from __future__ import annotations

import argparse
import contextlib
import ctypes
import fcntl
import math
import os
import shutil
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import NoReturn

FINISHED, BROKEN_OFF, REFUSED, NOT_FINISHED = 0, 1, 9, 75
PR_SET_PDEATHSIG, PR_SET_CHILD_SUBREAPER = 1, 36    # prctl(2): a signal when the parent dies; orphans further down fall to this process
ORDER = """This is round {number} of a longer job. You begin fresh: nothing of the earlier rounds is in your memory, and all that is worth knowing lies in {place}.

1. Read {place}/BRIEF.md whole, then {place}/PROGRESS.md. "Now" says where the work stands; what stands under "Tried" is not tried again.
2. Do the next step that promises most: one change, its test, its time. One step decided is worth more than three begun.
3. Before you end, rewrite "Now" so that a stranger could go on from it: the best version and where it lies, its time and how near that is to what the card
   allows, what limits it, what still runs and where its output will be, the next step and why it comes first. Forty lines at most. Add what was decided
   to "Tried", and to the log one line with `date -u`.
4. Is what the brief calls done reached, or its rule for stopping? Then write the file {place}/STOP with the reason in its first line. Can nothing be done
   until somebody else has done something (the door to the cards is closed, the judge is not there yet)? Then write {place}/WAITS, in its first line for
   what. After either no other round begins.

Then end your session; the next one begins by itself. Before that stop what you began and what has no end of its own (a server, a watch): your session
may wait for it. The rest ends with you, except runs at the door (`cards.py run`), whose output the next round reads. The whole job has {left} left.
"""


@dataclass(frozen=True)
class Round:
    number: int
    code: int | None      # None: it was ended, because its time was over or this program was told to end
    noted: bool           # did it write into PROGRESS.md?


def first_line(page: Path) -> str:
    return (page.read_text(errors="replace").strip() or "it does not say").splitlines()[0]


def lacking(place: Path) -> str:
    """Which of the two pages that every round begins with is not there, or empty?"""
    for name, what in (("BRIEF.md", "the order"), ("PROGRESS.md", "the page that every round goes on from")):
        if not (place / name).is_file() or not (place / name).read_bytes().strip():
            return f"{place / name} is missing or empty; it is {what}"
    return ""


def end(code: int, words: str) -> NoReturn:
    print(f"{ {FINISHED: 'FINISHED', BROKEN_OFF: 'BROKEN OFF', REFUSED: 'REFUSED', NOT_FINISHED: 'NOT FINISHED'}[code]}{words}", flush=True)
    sys.exit(code)


def utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def in_words(seconds: float) -> str:
    return f"{seconds / 3600:.1f} hours" if seconds >= 5400 else f"{seconds / 60:.0f} minutes"


def prctl(option: int, value: int) -> None:
    if ctypes.CDLL(None, use_errno=True).prctl(option, value, 0, 0, 0):
        raise OSError(ctypes.get_errno(), f"prctl {option}")


def below(top: int) -> tuple[dict[int, list[int]], list[int]]:
    """Every living process that descends from `top`, with the line from it up to there; and those children of `top` that have ended unasked for."""
    parent: dict[int, int] = {}
    ended: list[int] = []
    for stat in Path("/proc").glob("[0-9]*/stat"):
        with contextlib.suppress(OSError):              # it has gone meanwhile
            state, above = stat.read_text(errors="replace").rsplit(")", 1)[1].split()[:2]
            if state not in "ZX":
                parent[int(stat.parent.name)] = int(above)
            elif int(above) == top:
                ended.append(int(stat.parent.name))
    lines: dict[int, list[int]] = {}
    for pid, up in parent.items():
        line = [pid]
        while up != top and up in parent and up not in line:
            line.append(up)
            up = parent[up]
        if up == top:
            lines[pid] = line
    return lines, ended


def at_the_door(pid: int) -> bool:
    """Is it `cards.py run`? The door frees the cards behind a run and looks for card errors, so nobody but the door ends one."""
    with contextlib.suppress(OSError):
        words = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
        return any(w.rsplit(b"/", 1)[-1] == b"cards.py" and b"run" in words[i:] for i, w in enumerate(words))
    return False


def end_whole(session: subprocess.Popen[bytes]) -> bool:
    """Ends everything that descends from this program, but for the runs at the door and what those began. Was there anything?

    A word first (SIGTERM), for then git takes its locks away; force after ten seconds. What stands ABOVE a run at the door, such as a shell that
    waits for it, is ended by force at once, because it could hand the word on."""
    began, told, looks = time.monotonic(), set[int](), 0
    while looks < 2:                    # two that find nothing: a process whose parent ends during the one is not seen by it
        session.poll()
        lines, ended = below(os.getpid())
        for pid in ended:
            if pid != session.pid:      # that one's code is asked for by poll()
                os.waitpid(pid, 0)
        doors = {pid for pid in lines if at_the_door(pid)}
        above = {pid for door in doors for pid in lines[door]}
        ours = [pid for pid, line in lines.items() if not doors.intersection(line)]
        waited = time.monotonic() - began
        if ours and waited > 20:
            end(BROKEN_OFF, f": processes {ours} do not end. See what they are before anything begins here again")
        for pid in ours:
            how = signal.SIGKILL if pid in above or waited > 10 else signal.SIGTERM
            if how == signal.SIGKILL or pid not in told:
                with contextlib.suppress(ProcessLookupError, PermissionError):
                    os.kill(pid, how)
            told.add(pid)
        looks = 0 if ours else looks + 1
        time.sleep(0.1)
    return bool(told)


def one(place: Path, cwd: Path, command: list[str], number: int, until: float, told: list[int]) -> Round:
    folder = place / f"rounds/{number:03d}"
    folder.mkdir()
    (folder / "order.md").write_text(ORDER.format(number=number, place=place, left=in_words(until - time.monotonic())))
    page, began = place / "PROGRESS.md", utc()
    before = page.read_bytes()
    (folder / "progress-before.md").write_bytes(before)
    print(f"{began} round {number} begins; its words: {folder / 'said.txt'}", flush=True)
    with (folder / "order.md").open("rb") as order, (folder / "said.txt").open("wb") as said:
        session = subprocess.Popen(command, cwd=cwd, stdin=order, stdout=said, stderr=subprocess.STDOUT, start_new_session=True,
                                   preexec_fn=lambda: prctl(PR_SET_PDEATHSIG, signal.SIGTERM))
    while session.poll() is None and not told and time.monotonic() < until:
        time.sleep(0.2)
    code = session.returncode           # None: it has not ended by itself
    left = end_whole(session)
    r = Round(number, code, page.exists() and page.read_bytes() != before)
    with (place / "rounds/LEDGER.tsv").open("a") as f:
        f.write(f"{number}\t{began}\t{utc()}\t{'ended' if code is None else f'code {code}'}\t{'PROGRESS.md written' if r.noted else 'nothing written'}\n")
    if left and code is not None:
        print(f"ended what round {number} had left running", flush=True)
    return r


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    cut = argv.index("--") if "--" in argv else len(argv)
    p = argparse.ArgumentParser(usage="rounds.py PLACE --hours H [--rounds N] [--in WORKTREE] -- COMMAND ...")
    p.add_argument("place", type=Path)
    p.add_argument("--hours", type=float, required=True)
    p.add_argument("--rounds", type=int)
    p.add_argument("--in", dest="cwd", type=Path)
    a = p.parse_args(argv[:cut])
    command, place = argv[cut + 1:], a.place.resolve()
    if not command or not 0 < a.hours < math.inf or (a.rounds is not None and a.rounds < 1):
        p.error("a command behind --, a number of hours above 0 and, if you count them, one round or more")
    cwd = a.cwd.resolve() if a.cwd else place
    if lack := lacking(place):
        end(REFUSED, f": {lack} (templates/KERNEL-BRIEF.md, templates/PROGRESS.md)")
    if not cwd.is_dir():
        end(REFUSED, f": {cwd} is no folder")
    if not shutil.which(str(cwd / command[0]) if "/" in command[0] else command[0]):
        end(REFUSED, f": {command[0]} is no program that can be started in {cwd}")
    if (place / "STOP").exists():
        end(FINISHED, f" already: {first_line(place / 'STOP')}. To go on, change the brief and take STOP away")
    (place / "rounds").mkdir(exist_ok=True)
    lock = (place / "rounds/LOCK").open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        end(REFUSED, f": another rounds.py is already at work in {place}")
    told: list[int] = []                # the signals that asked this program to end. They are noted, and nothing is cut off in its middle
    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        if signal.getsignal(s) != signal.SIG_IGN:       # nohup, or a shell's `&`, has said that this one is not to matter
            signal.signal(s, lambda which, _: told.append(which))
    prctl(PR_SET_CHILD_SUBREAPER, 1)    # so that end_whole() finds a process whose own parent is gone
    if (place / "WAITS").exists():
        print(f"it waited for {first_line(place / 'WAITS')}; you start it again, so that is there now", flush=True)
        (place / "WAITS").unlink()
    over, done = time.monotonic() + a.hours * 3600, 0
    while True:
        number = 1 + max((int(f.name) for f in (place / "rounds").iterdir() if f.name.isdigit()), default=0)
        r = one(place, cwd, command, number, over, told)
        done += 1
        rounds = f"{done} round{'s' if done > 1 else ''}"
        said = place / f"rounds/{number:03d}/said.txt"
        if (place / "STOP").exists():
            end(FINISHED, f" after {rounds}: {first_line(place / 'STOP')}")
        if lack := lacking(place):
            end(BROKEN_OFF, f": after round {number} {lack}. As the page was before that round: {place / f'rounds/{number:03d}/progress-before.md'}")
        if (place / "WAITS").exists():
            end(NOT_FINISHED, f" after {rounds}: it waits for {first_line(place / 'WAITS')}. When that is there, the same command goes on")
        if told:
            end(NOT_FINISHED, f" after {rounds}: it was told to end ({signal.Signals(told[0]).name}). The same command goes on from {place / 'PROGRESS.md'}")
        if r.code is None:
            end(NOT_FINISHED, f" after {rounds}: the {a.hours:g} hours are over and round {number} was ended. The same command goes on from {place / 'PROGRESS.md'}")
        if r.code != 0:
            end(BROKEN_OFF, f": round {number} ended with code {r.code}. Its last words are in {said}")
        if not r.noted:
            end(BROKEN_OFF, f": round {number} wrote nothing into PROGRESS.md; the next would begin where it began. What it said: {said}")
        if done == a.rounds or time.monotonic() >= over:
            end(NOT_FINISHED, f" after {rounds}, as many as were allowed. The same command goes on from {place / 'PROGRESS.md'}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
