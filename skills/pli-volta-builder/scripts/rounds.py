#!/usr/bin/env python3
"""rounds.py PLACE --hours H [--rounds N] [--in WORKTREE] -- COMMAND ... : a long job in rounds, every round a fresh session of an agent.

A session that has worked for hours carries everything it ever read, and grows slow and stubborn; a fresh one that finds all that matters on the
disk goes on better (references/kernel-building.md, "A long job"). This program begins the next session when one has ended.

PLACE    a builder's folder (`campaign.py builder` makes it): BRIEF.md says what to do and when to stop, PROGRESS.md where the work stands
COMMAND  begins ONE session of your agent, which reads its order from standard input, works and ends. Its price and its rights are your choice.
         Nobody is there to be asked, so the command itself allows what the job needs: to write in the worktree AND in PLACE, to compile, to
         test, to commit:
           rounds.py builders/gate --hours 8 --in worktrees/gate -- claude -p --add-dir "$PWD/builders/gate" --permission-mode acceptEdits
               --allowedTools "Bash(nvcc *) Bash(python3 *) Bash(git *)"
         Codex: codex exec --sandbox workspace-write --add-dir "$PWD/builders/gate" -      (.git stays closed to it there: you commit)
--hours  how long all rounds together may take; there is none by default, for every hour costs. At the end the running session is ended whole.
         What a session began ends with it, except runs at the door (cards.py). --rounds: not more rounds than this
--in     where the session works; without it in PLACE

It ends, and its last line says how:
  0   FINISHED      a session wrote the file STOP into PLACE: its first line is the reason
  75  NOT FINISHED  the hours or the rounds are used up; or a session wrote WAITS, because somebody else must do something first: its first line
                    says what. Everything is on the disk: the same command goes on
  1   BROKEN OFF    a session ended with an error, or wrote nothing into PROGRESS.md, so that the next would begin where it began. Read why; in
                    the first round it is most often a right that COMMAND did not give
  9   REFUSED       no order, no page to go on from, or somebody is at work here already
Each round's order and words lie in PLACE/rounds/NNN/, a line for each in PLACE/rounds/LEDGER.tsv. Start it in the background or in a terminal
that stays. Its test: tests/test_rounds.py.
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import os
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import NoReturn

FINISHED, BROKEN_OFF, REFUSED, NOT_FINISHED = 0, 1, 9, 75
ORDER = """This is round {number} of a longer job. You begin fresh: nothing of the earlier rounds is in your memory, and all that is worth knowing lies in {place}.

1. Read {place}/BRIEF.md whole, then {place}/PROGRESS.md. "Now" says where the work stands; what stands under "Tried" is not tried again.
2. Do the next step that promises most: one change, its test, its time. One step decided is worth more than three begun.
3. Before you end, rewrite "Now" so that a stranger could go on from it: the best version and where it lies, its time and how near that is to what the card
   allows, what limits it, what still runs and where its output will be, the next step and why it comes first. Forty lines at most. Add what was decided
   to "Tried", and to the log one line with `date -u`.
4. Is what the brief calls done reached, or its rule for stopping? Then write the file {place}/STOP with the reason in its first line. Can nothing be done
   until somebody else has done something (the door to the cards is closed, the judge is not there yet)? Then write {place}/WAITS, in its first line for
   what. After either no other round begins.

Then end your session; the next one begins by itself. What you began ends with it, except runs at the door (`cards.py run`). Wait for nothing that has
no end of its own. The whole job has {left} left.
"""


@dataclass(frozen=True)
class Round:
    number: int
    code: int | None      # None: its time was over and it was ended
    noted: bool           # did it write into PROGRESS.md?


def first_line(page: Path) -> str:
    return (page.read_text().strip() or "it does not say").splitlines()[0]


def end(code: int, words: str) -> NoReturn:
    print(f"{ {FINISHED: 'FINISHED', BROKEN_OFF: 'BROKEN OFF', REFUSED: 'REFUSED', NOT_FINISHED: 'NOT FINISHED'}[code]}{words}", flush=True)
    sys.exit(code)


def utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def in_words(seconds: float) -> str:
    return f"{seconds / 3600:.1f} hours" if seconds >= 5400 else f"{seconds / 60:.0f} minutes"


def alive(group: int) -> bool:
    try:
        os.killpg(group, 0)
    except ProcessLookupError:
        return False
    return True


def end_whole(session: subprocess.Popen[bytes]) -> bool:
    """Ends whatever is left in the session's own process group. Was there anything?"""
    if not alive(session.pid):
        return False
    for how in (signal.SIGTERM, signal.SIGKILL):
        with contextlib.suppress(ProcessLookupError):
            os.killpg(session.pid, how)
        for _ in range(100):        # ten seconds each
            session.poll()          # one that has ended stays in its group until somebody asks for it
            if not alive(session.pid):
                return True
            time.sleep(0.1)
    raise RuntimeError(f"process group {session.pid} does not end")


def one(place: Path, cwd: Path, command: list[str], number: int, seconds: float) -> Round:
    folder = place / f"rounds/{number:03d}"
    folder.mkdir()
    (folder / "order.md").write_text(ORDER.format(number=number, place=place, left=in_words(seconds)))
    page, began = place / "PROGRESS.md", utc()
    before = page.read_bytes()
    print(f"{began} round {number} begins; its words: {folder / 'said.txt'}", flush=True)
    code: int | None = None
    with (folder / "order.md").open("rb") as order, (folder / "said.txt").open("wb") as said:
        session = subprocess.Popen(command, cwd=cwd, stdin=order, stdout=said, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = session.wait(seconds)
        except subprocess.TimeoutExpired:
            pass
        finally:
            left = end_whole(session)
    if left and code is not None:
        print(f"ended what round {number} had left running", flush=True)
    r = Round(number, code, page.exists() and page.read_bytes() != before)
    with (place / "rounds/LEDGER.tsv").open("a") as f:
        f.write(f"{number}\t{began}\t{utc()}\t{'time over' if code is None else f'code {code}'}\t{'PROGRESS.md written' if r.noted else 'nothing written'}\n")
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
    if not command or a.hours <= 0 or (a.rounds is not None and a.rounds < 1):
        p.error("a command behind --, hours above 0 and, if you count them, one round or more")
    for name, what in (("BRIEF.md", "the order"), ("PROGRESS.md", "the page that every round goes on from")):
        if not (place / name).is_file() or not (place / name).read_text().strip():
            end(REFUSED, f": {place / name} is missing or empty; it is {what} (templates/KERNEL-BRIEF.md, templates/PROGRESS.md)")
    if (place / "STOP").exists():
        end(FINISHED, f" already: {first_line(place / 'STOP')}. To go on, change the brief and take STOP away")
    (place / "rounds").mkdir(exist_ok=True)
    lock = (place / "rounds/LOCK").open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        end(REFUSED, f": another rounds.py is already at work in {place}")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(128 + signal.SIGTERM))     # so that `finally` ends the session too
    if (place / "WAITS").exists():
        print(f"it waited for {first_line(place / 'WAITS')}; you start it again, so that is there now", flush=True)
        (place / "WAITS").unlink()
    over, done = time.monotonic() + a.hours * 3600, 0
    while True:
        number = 1 + max((int(f.name) for f in (place / "rounds").iterdir() if f.name.isdigit()), default=0)
        r = one(place, a.cwd.resolve() if a.cwd else place, command, number, over - time.monotonic())
        done += 1
        rounds = f"{done} round{'s' if done > 1 else ''}"
        said = place / f"rounds/{number:03d}/said.txt"
        if (place / "STOP").exists():
            end(FINISHED, f" after {rounds}: {first_line(place / 'STOP')}")
        if (place / "WAITS").exists():
            end(NOT_FINISHED, f" after {rounds}: it waits for {first_line(place / 'WAITS')}. When that is there, the same command goes on")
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
