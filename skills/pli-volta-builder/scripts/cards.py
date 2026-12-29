#!/usr/bin/env python3
"""cards.py : the door to the cards. Every test and every launch of a campaign goes through it, so that a dozen builders
(and more than one build) can use the same cards at once without meeting on one.

  cards.py setup campaign.json --state FOLDER      write a first settings file from what this machine shows, and the cards' health today
  cards.py run [options] -- COMMAND ARGS...        one test: waits in line for its cards, runs, watches, frees them
      --cards any | fast | board | fastboard | board:A | board:A+B | all | none      (default any)
      --cards 4 | 0,1,2,3 | 8/9/10 | 0,1/2,3      this card; all four; ONE of three, the first that is free in this order; the one pair or the other
      --seconds N        the longest it may take (default: the build's longest_s)
      --build B --who W --tag T      whose it is and what it is called (default: the first build, your user name, the program's name)
      --tool memcheck | racecheck | synccheck      under NVIDIA's compute-sanitizer
      --timed            a time that counts: every other card stands still and no processor work starts meanwhile
      --no-wait          leave with 75 when the cards are not free now
  cards.py status                    who is on which card, who waits, what is out
  cards.py healthy [--take]          is every card as well as at setup? (9 when not)   --take: a card was changed or looked at: today is the new measure
  cards.py give CARD BUILD/WHO       a card of its own for one builder;   cards.py share CARD   back to everybody
  cards.py quiet on [--build B] [--why WORDS]      a bench: nothing starts but that build's --timed runs; tells what still runs;   cards.py quiet off
  cards.py quiet on --nobody [--why WORDS]         a launch whose driver starts the server itself: nothing at all starts; comes back when every card is free
  cards.py back program NAME | back card N | open WORDS      after somebody has looked (see FAULTS)
  cards.py watch [--minutes 3] [--share 0.5]       one line whenever so many cards have stood idle so long

The door stands on the machine that has the cards. From another one: ssh MACHINE cards.py --campaign FILE run ... : its locks do not reach over a network
drive, and a run goes on when the line is cut. One door for a machine: where a ledger or a door is in use already, use that one.

In COMMAND the word {} becomes the card numbers, e.g. 4,5,6,7. The program sees only its cards (CUDA_VISIBLE_DEVICES, in the
order nvidia-smi counts them) and finds the numbers in $CARDS too. Its words go to STATE/out/, their end to the screen.

WHO GOES FIRST. The builds stand in the order of cards.builds in the settings. A run of a later build takes a card only while
nobody of an earlier build waits for one like it. A builder has at most `seats` single-card tests at the cards at a time.
A run for several cards is, after ten seconds, next in line of one board: what comes free there is kept for it (without that,
four cards are never free together beside the tests for one). Runs of later builds never hold cards that way.

HOW A RUN ENDS. By itself; or when its time is over, a card reaches heat_stop_c, or the door is told to stop: then every process
of it is frozen, the cards finish what they hold, and only then it is ended. (Ending one rank while the others still read its
memory is itself a card fault, Xid 31.) What it leaves on the cards is ended by exact number, and only what the run itself began, also
what it had sent into the background. Anything else on a card is left alone, and the card is out of the line until somebody has looked.
The run is watched by a process of its own: if your terminal is closed or your shell is gone, the test goes on to its end or its limit.
`kill` (SIGTERM) and Ctrl-C are the word to stop. An agent's tool sends the same SIGTERM when its own time is over: give it more than --seconds.

FAULTS. The kernel's log is compared before and after. A new Xid line on its cards shuts this PROGRAM out until its fault is found.
Without the owner's standing word in the settings it also closes the whole door: nothing new starts, what runs may end (the crash
rule). With that word, tests go on after codes 13, 31 and 43 (a program's own mistake) while every card is as healthy as at setup;
any other code, or a card with new memory errors, retired pages or a narrower link, takes the cards out until a person has looked.

EXIT: the program's own; 9 refused or a new Xid line; 75 not now (--no-wait); 124 its time was over; 125 heat or health; 2 usage.
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import ctypes
import fcntl
import getpass
import json
import os
import re
import signal
import subprocess
import sys
import time
import traceback
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # Python leaves it out where PYTHONSAFEPATH is set
from campaign import Campaign, SettingsError, ledger, load, utc, write_whole

PROGRAM_CODES = {13, 31, 43}   # a wrong address, a page fault, a kernel stopped: a program's mistake, not a card's
GATHER_AFTER_S = 10.0
GRACE_S = 2.0                  # a later build looks once more after this long: somebody of an earlier one may just have come
LOOK_S = 2.0
FIELDS = ("index", "pci.bus_id", "memory.used", "temperature.gpu", "ecc.errors.uncorrected.volatile.total",
          "retired_pages.single_bit_ecc.count", "retired_pages.double_bit.count", "retired_pages.pending", "pcie.link.width.current",
          "ecc.errors.uncorrected.volatile.device_memory")   # the total alone has said 0 on a card with an error behind it


class Refused(Exception):
    def __init__(self, words: str, code: int = 9) -> None:
        super().__init__(words)
        self.code = code


# ---- what the machine says ------------------------------------------------------------------------------------------

def place_of(bus: str) -> str:
    """'00000000:1E:00.0' (nvidia-smi) and '0000:1e:00' (the kernel) name the same place."""
    domain, number, device = bus.strip().split(":")
    return f"{int(domain, 16):x}:{int(number, 16):02x}:{int(device.split('.')[0], 16):02x}"


@dataclass(frozen=True)
class Card:
    index: int
    place: str
    used_mib: int
    heat_c: int | None
    errors: tuple[int, int, int]   # uncorrected since start, pages retired for single and for double errors
    pending: bool
    width: int                     # lanes of its PCIe link; 0 when not told


def read_cards(c: Campaign, only: tuple[int, ...] | None = None) -> dict[int, Card]:
    cmd = [*c.cards.nvidia_smi, f"--query-gpu={','.join(FIELDS)}", "--format=csv,noheader,nounits"]
    if only is not None:
        cmd += ["-i", ",".join(map(str, only))]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise Refused(f"nvidia-smi ended with {r.returncode}: {(r.stdout + r.stderr).strip()[:200]}")
    got = {}
    for line in filter(None, map(str.strip, r.stdout.splitlines())):
        w = [x.strip() for x in line.split(",")]
        if len(w) != len(FIELDS) or not w[2].isdigit():
            raise Refused(f"nvidia-smi said something else than was asked: {line[:120]}")
        n = [int(x) if x.isdigit() else 0 for x in w]
        got[n[0]] = Card(n[0], place_of(w[1]), n[2], n[3] if w[3].isdigit() else None, (max(n[4], n[9]), n[5], n[6]), w[7].lower() == "yes", n[8])
    if missing := sorted(set(only or ()) - set(got)):
        raise Refused(f"card {missing[0]} does not answer nvidia-smi")
    return got


def baseline(c: Campaign) -> dict[int, Card]:
    try:
        rows = json.loads((c.state / "baseline.json").read_text())
    except FileNotFoundError:
        raise Refused(f"no {c.state / 'baseline.json'}: run `cards.py healthy` once while the cards are well; its first run writes down how they are") from None
    return {r["index"]: Card(r["index"], r["place"], 0, None, tuple(r["errors"]), False, r["width"]) for r in rows}


def unwell(card: Card, before: Card | None) -> str:
    if before is None or before.place != card.place:
        return f"card {card.index} is not where it was at setup: run `cards.py healthy --take` after a change of the machine"
    for name, old, new in zip(("uncorrected memory errors", "pages retired for single errors", "pages retired for double errors"), before.errors, card.errors):
        if new > old:
            return f"card {card.index}: {name} {old} -> {new}"
    if card.pending:
        return f"card {card.index}: a page waits to be retired at the next start"
    return f"card {card.index}: its link has {card.width} lanes, {before.width} at setup" if card.width < before.width else ""


@dataclass(frozen=True)
class Xid:
    place: str
    code: int
    text: str


def xid_lines(c: Campaign) -> list[Xid]:
    if c.cards.kernel_log is None:
        return []
    r = subprocess.run(c.cards.kernel_log, capture_output=True, text=True, errors="replace")
    if r.returncode or not any(x.strip() and not x.startswith("-- ") for x in r.stdout.splitlines()):   # without -q journalctl says "-- No entries --"
        raise Refused("the kernel's log cannot be read, so card faults would go unseen. Put this user into the group systemd-journal, or name a command that may "
                      f"read it in cards.kernel_log (e.g. sudo -n journalctl ...). It said: {(r.stderr or 'nothing').strip()[:160]}")
    found = []
    for line in r.stdout.splitlines():
        if m := re.search(r"NVRM: Xid \(PCI:([0-9A-Fa-f]+:[0-9A-Fa-f]+:[0-9A-Fa-f]+)(?:\.\d)?\): (\d+)", line):
            found.append(Xid(place_of(m[1]), int(m[2]), line.strip()))
    return found


# ---- locks and notes ------------------------------------------------------------------------------------------------
# An flock is let go by the kernel when its holder ends, however it ends: nobody has to clean up after a killed program.

def lock(path: Path, wait: bool) -> int | None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o664)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
    except BlockingIOError:
        os.close(fd)
        return None
    return fd


def held(path: Path) -> bool:
    if not path.exists():
        return False
    fd = os.open(path, os.O_RDWR)
    try:
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        return False
    except BlockingIOError:
        return True
    finally:
        os.close(fd)


def drop(fds: list[int]) -> None:
    while fds:
        os.close(fds.pop())


def quiet(c: Campaign) -> dict | None:
    """Who measures now, or None. A note left by a --timed run that is gone counts for nothing. Without a build it is a launch: no run may start."""
    p = c.state / "QUIET"
    with contextlib.suppress(FileNotFoundError):
        note = json.loads(p.read_text())
        if not note["run"] or held(c.state / "locks" / f"run-{note['run']}"):
            return note
        p.unlink()
    return None


def closed(c: Campaign) -> str:
    with contextlib.suppress(FileNotFoundError):
        return (c.state / "CLOSED").read_text().strip()
    return ""


# ---- standing in line -----------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Run:
    build: str
    who: str
    tag: str
    asks: str                          # what was asked for, also the name of its line
    sets: tuple[tuple[int, ...], ...]  # the cards that would do, best first
    seconds: int
    timed: bool
    tool: str
    command: tuple[str, ...]
    program: str

    @property
    def me(self) -> str:
        return f"{self.build}/{self.who}"


def sets_for(c: Campaign, asked: str) -> tuple[str, tuple[tuple[int, ...], ...]]:
    k = c.cards
    slow_first = sorted(k.all, key=lambda i: (i in k.fast, i))   # leave the fast ones to those who ask for them
    boards = sorted(k.boards.values(), key=lambda b: (set(b) <= k.fast, b))
    if asked == "none":
        return asked, ((),)
    if asked == "any":
        return asked, tuple((i,) for i in slow_first)
    if asked == "fast":
        sets = tuple((i,) for i in sorted(k.fast))
    elif asked == "board":
        sets = tuple(boards)
    elif asked == "fastboard":
        sets = tuple(b for b in boards if set(b) <= k.fast)
    elif asked == "all":
        sets = (k.all,)
    elif asked.startswith("board:"):
        names = asked[6:].split("+")
        if not set(names) <= set(k.boards):
            raise Refused(f"no board {'+'.join(sorted(set(names) - set(k.boards)))} (there are {', '.join(k.boards)})", 2)
        sets = (tuple(sorted(i for n in set(names) for i in k.boards[n])),)
    elif re.fullmatch(r"\d+([,/]\d+)*", asked):
        sets = tuple(tuple(sorted(set(map(int, one.split(","))))) for one in asked.split("/"))
        if unknown := {i for one in sets for i in one} - set(k.all):
            raise Refused(f"no card {min(unknown)} in the settings", 2)
        if len({len(one) for one in sets}) > 1:
            raise Refused(f"--cards {asked}: every choice has the same number of cards", 2)
    else:
        raise Refused(f"--cards {asked}: any, fast, board, fastboard, board:NAME, all, none or numbers: 0,1 is both, 0/1 one of them", 2)
    if not sets:
        raise Refused(f"--cards {asked}: the settings name no such cards", 2)
    named = len(sets) == 1 or asked[0].isdigit()       # its line carries the numbers, for wanted_before()
    return ("-or-".join("-".join(map(str, one)) for one in sets) if named else asked), sets


def line_of(c: Campaign, build: str, key: str) -> Path:
    return c.state / "locks" / f"line-{c.cards.builds.index(build)}-{key}"


def wanted_before(c: Campaign, build: str, cards: tuple[int, ...]) -> bool:
    """Somebody of a build that goes first stands in line for one of these cards, or gathers a board that holds one."""
    if any(held(c.state / "locks" / f"next-{c.cards.board_of(i)}") for i in cards):
        return True
    for p in (c.state / "locks").glob("line-*"):
        _, rank, key = p.name.split("-", 2)
        if int(rank) >= c.cards.builds.index(build):
            continue
        wants = True if key in ("any", "board") else bool(set(cards) & c.cards.fast) if key in ("fast", "fastboard") else \
            bool(set(cards) & set(map(int, re.findall(r"\d+", key)))) if key != "none" else False
        if wants and held(p):
            return True
    return False


def in_line(c: Campaign, r: Run, cards: tuple[int, ...]) -> bool:
    for i in cards:
        own = c.state / "own" / f"card-{i}"
        if (c.state / "out" / f"card-{i}").exists() or (own.exists() and own.read_text().strip() != r.me):
            return False
    return True


def ready(c: Campaign, cards: tuple[int, ...]) -> bool:
    """Empty and as healthy as at setup. A card that is not healthy leaves the line here, before anything runs on it."""
    if not cards:
        return True
    before = baseline(c)
    good = True
    for card in read_cards(c, cards).values():
        if why := unwell(card, before.get(card.index)):
            take_out(c, card.index, why)
            good = False
        good = good and card.used_mib <= c.cards.empty_mib
    return good


def take_out(c: Campaign, card: int, why: str) -> None:
    (c.state / "out").mkdir(parents=True, exist_ok=True)
    write_whole(c.state / "out" / f"card-{card}", f"{utc()} {why}\n")
    ledger(c, "OUT", str(card), "-", why)


def whose(note: dict) -> str:
    return f"{note['build']} is measuring" if note["build"] else "a launch has every card"


def stop_asking(c: Campaign, r: Run) -> str:
    """Why nothing may start now, or nothing."""
    if why := closed(c):
        raise Refused(f"the door is closed: {why}\nNothing starts until the owner has looked and says `cards.py open WORDS`.")
    if (q := quiet(c)) and not (r.timed and r.build == q["build"]):
        return f"{whose(q)} since {q['utc']} ({q['why']})"
    return ""


def acquire(c: Campaign, r: Run, no_wait: bool) -> tuple[tuple[int, ...], list[int]]:
    """The cards of one of r.sets and the locks that go with them. The first of each line asks; the others sleep behind it, so that
    fifty waiting tests do not start hundreds of small programs a second."""
    locks = c.state / "locks"
    first = r.build == c.cards.builds[0]
    keep: list[int] = []
    waiting = c.state / "waiting" / f"{os.getpid()}"
    note = lock(waiting, True)
    waiting.write_text(json.dumps({"me": r.me, "asks": r.asks, "since": time.time()}))
    try:
        if r.sets == ((),):
            seats = [locks / f"processors-{r.build}"]   # one run without cards of a build at a time
        elif len(r.sets[0]) == 1 and not r.timed:
            seats = [locks / f"seat-{r.build}-{r.who}-{n}" for n in range(c.cards.seats)]
        else:
            seats = []
        while seats:
            if (got := next((fd for p in seats if (fd := lock(p, False)) is not None), None)) is not None:
                keep.append(got)
                break
            if no_wait:
                raise Refused("not now: your seats at the cards are taken", 75)
            time.sleep(1)
        line = lock(line_of(c, r.build, r.asks), not no_wait)
        if line is None:
            raise Refused("not now: others stand in this line", 75)
        keep.append(line)
        began, told = time.monotonic(), ""
        while True:
            if why := stop_asking(c, r):
                if no_wait:
                    raise Refused(f"not now: {why}", 75)
                if why != told:
                    print(f"{utc()} waiting: {why}", flush=True)
                    told = why
                time.sleep(2)
                continue
            if not any(in_line(c, r, s) for s in r.sets):
                raise Refused(f"no card for --cards {r.asks}: all of them are out or belong to somebody (see `cards.py status`)")
            for cards in r.sets:
                need = c.cards.all if r.timed else cards
                if not in_line(c, r, cards) or (cards and wanted_before(c, r.build, cards)):
                    continue
                fds = []
                for i in need:
                    if (fd := lock(locks / f"card-{i}", False)) is None:
                        break
                    fds.append(fd)
                if len(fds) == len(need):
                    if not first:
                        time.sleep(GRACE_S)
                    if (first or not cards or not wanted_before(c, r.build, cards)) and not stop_asking(c, r) and ready(c, cards):
                        os.close(keep.pop())   # the line
                        return cards, keep + fds
                drop(fds)
            if no_wait:
                raise Refused("not now: the cards are in use", 75)
            many = len(r.sets[0]) > 1 or r.timed
            if many and first and time.monotonic() - began >= (0 if r.timed else GATHER_AFTER_S):
                if got := gather(c, r, keep):
                    return got
            time.sleep(1)
    except BaseException:
        drop(keep)
        raise
    finally:
        waiting.unlink(missing_ok=True)
        if note is not None:
            os.close(note)


def gather(c: Campaign, r: Run, keep: list[int]) -> tuple[tuple[int, ...], list[int]] | None:
    """Next in line of a board: keeps what comes free there until all of it is here."""
    locks = c.state / "locks"
    for cards in r.sets:
        need = c.cards.all if r.timed else cards
        if not in_line(c, r, cards):
            continue
        names = sorted({c.cards.board_of(i) for i in need})
        nexts: list[int] = []
        for n in names:   # in one order everywhere, so that two that gather can never wait for each other
            if (fd := lock(locks / f"next-{n}", len(names) > 1)) is None:
                break
            nexts.append(fd)
        if len(nexts) < len(names):
            drop(nexts)
            continue
        got: dict[int, int] = {}
        while in_line(c, r, cards) and not stop_asking(c, r):
            for i in need:
                if i not in got and (fd := lock(locks / f"card-{i}", False)) is not None:
                    got[i] = fd
            if len(got) == len(need) and ready(c, cards):
                os.close(keep.pop())   # the line: the next one may gather behind us
                drop(nexts)
                return cards, keep + list(got.values())
            time.sleep(0.5)
        drop(list(got.values()))
        drop(nexts)
        return None
    return None


# ---- the run itself -------------------------------------------------------------------------------------------------

def born(pid: int) -> str:
    """When a process began, by the kernel's count: a number that was given to another process since does not count as ours."""
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
    except (OSError, IndexError):
        return ""


def adopt() -> None:
    """From now on a process whose parent is gone falls to this one and not to the machine's first, so that family() never loses it."""
    if ctypes.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0):   # PR_SET_CHILD_SUBREAPER
        raise OSError(ctypes.get_errno(), "prctl(PR_SET_CHILD_SUBREAPER)")


def family() -> dict[int, str]:
    """Everything that descends from this process now: number -> when it began."""
    found, todo = {}, [os.getpid()]
    while todo:
        pid = todo.pop()
        if pid in found or not (since := born(pid)):
            continue
        found[pid] = since
        for p in Path(f"/proc/{pid}/task").glob("*/children"):
            with contextlib.suppress(OSError):
                todo += map(int, p.read_text().split())
    del found[os.getpid()]
    return found


def send(ours: dict[int, str], sig: int) -> list[int]:
    hit = []
    for pid, since in ours.items():
        if born(pid) == since:
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.kill(pid, sig)
                hit.append(pid)
    return hit


def on_cards(c: Campaign, places: set[str]) -> list[int]:
    r = subprocess.run([*c.cards.nvidia_smi, "--query-compute-apps=pid,gpu_bus_id", "--format=csv,noheader"], capture_output=True, text=True)
    rows = [x.split(",") for x in r.stdout.splitlines() if x.count(",") == 1]
    return sorted({int(p) for p, bus in rows if p.strip().isdigit() and place_of(bus) in places})


def follow(c: Campaign, r: Run, cards: tuple[int, ...], run_id: str) -> dict:
    """Runs the command to its end, in a process that nobody's shell can take with it."""
    told: list[int] = []
    signal.signal(signal.SIGTERM, lambda *_: told.append(1))
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    adopt()
    names = ",".join(map(str, cards))
    facts = read_cards(c, cards) if cards else {}
    places = {f.place for f in facts.values()}
    before = collections.Counter(x.text for x in xid_lines(c)) if cards else collections.Counter()
    for i in cards:
        (c.state / "now").mkdir(parents=True, exist_ok=True)
        write_whole(c.state / "now" / f"card-{i}", json.dumps({"me": r.me, "tag": r.tag, "began": time.time(), "seconds": r.seconds, "run": run_id}))
    ledger(c, "USING", names or "none", r.me, f"{r.tag}{' ' + r.tool if r.tool else ''}{' timed' if r.timed else ''}, at most {r.seconds} s")
    command = [w.replace("{}", names) for w in r.command]
    if r.tool:
        command = ["compute-sanitizer", "--tool", r.tool, "--error-exitcode", "17", *command]
    env = {**os.environ, "CUDA_DEVICE_ORDER": "PCI_BUS_ID", "CUDA_VISIBLE_DEVICES": names, "CARDS": names}
    began, why, hottest, code = time.monotonic(), "", 0, 127
    with (c.state / "out" / f"{run_id}.log").open("wb") as words:
        try:
            child = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL, stdout=words, stderr=subprocess.STDOUT, start_new_session=True)
        except OSError as e:
            words.write(f"{command[0]}: {e.strerror}\n".encode())
            child = None
        look = 0.0
        while child and child.poll() is None and not why:
            if cards and time.monotonic() >= look:
                look = time.monotonic() + LOOK_S
                try:
                    for f in read_cards(c, cards).values():
                        hottest = max(hottest, f.heat_c or 0)
                        if (f.heat_c or 0) >= c.cards.heat_stop_c:
                            why = f"heat: card {f.index} at {f.heat_c} C"
                except Refused as e:
                    why = f"health: {e}"
            if time.monotonic() - began > r.seconds:
                why = f"time: its {r.seconds} s were over"
            elif told:
                why = "told to stop"
            time.sleep(0.05)
        if child and why and child.poll() is None:
            send(family(), signal.SIGSTOP)
            send(family(), signal.SIGSTOP)   # and what came into being meanwhile
            time.sleep(c.cards.drain_s if cards else 0)
            send(family(), signal.SIGKILL)
        if child:
            code = child.wait()
    took = time.monotonic() - began
    left = ""
    for turn in range(20):
        if not cards or all(f.used_mib <= c.cards.empty_mib for f in read_cards(c, cards).values()):
            break
        if turn in (8, 14):   # it had its time to go by itself
            ours = family()
            if there := {p: ours[p] for p in on_cards(c, places) if p in ours}:
                left = f"left {len(there)} process(es) on the cards, ended now"
                send(there, signal.SIGTERM if turn == 8 else signal.SIGKILL)
        time.sleep(0.5)
    else:
        for i in cards:
            take_out(c, i, f"not empty after {r.tag} of {r.me}; on it now: {on_cards(c, places) or 'nothing nvidia-smi can name'}")
        left = "the cards are not empty and are out of the line until somebody has looked"
    time.sleep(0.5 if cards else 0)   # the kernel's log is written a moment later than the program ends
    new = [x for x in xid_lines(c) if x.place in places and not before[x.text]] if cards else []
    verdict = fault(c, r, cards, new) if new else ""
    end = 9 if new else 124 if why.startswith("time") else 125 if why.startswith("he") else code if code >= 0 else 128 - code
    ledger(c, "FREE", names or "none", r.me, f"{r.tag} exit {end}{', ' + why if why else ''}, {took:.0f} s{f', {hottest} C' if hottest else ''}, new Xid lines {len(new) if c.cards.kernel_log else 'NOT CHECKED'}")
    return {"exit": end, "why": "; ".join(x for x in (why, left) if x), "seconds": round(took, 1), "hottest_c": hottest, "xid": [x.text for x in new], "verdict": verdict}


def fault(c: Campaign, r: Run, cards: tuple[int, ...], new: list[Xid]) -> str:
    fd = lock(c.state / "locks" / "fault", True)
    try:
        codes = sorted({x.code for x in new})
        name = f"{r.build}-{r.who}-{r.program}"
        (c.state / "out").mkdir(parents=True, exist_ok=True)
        with (c.state / "out" / f"program-{name}").open("a") as f:
            f.write("".join(f"{utc()} {r.tag}: {x.text}\n" for x in new))
        words = f"Xid {', '.join(map(str, codes))} on cards {','.join(map(str, cards))} from {r.tag} of {r.me}"
        before = baseline(c)
        try:
            sick = [w for card in read_cards(c).values() if card.index in c.cards.all and (w := unwell(card, before.get(card.index)))]
        except Refused as e:
            sick = [str(e)]
        if set(codes) <= PROGRAM_CODES and not sick and c.cards.owner_word_on_program_faults:
            verdict = f"{words}: the program's own fault, every card healthy; work goes on by the owner's word ({c.cards.owner_word_on_program_faults})"
        else:
            for i in cards:
                take_out(c, i, words + (f"; {'; '.join(sick)}" if sick else ""))
            if not c.cards.owner_word_on_program_faults or sick or not set(codes) <= PROGRAM_CODES:
                verdict = f"{words}{'; ' + '; '.join(sick) if sick else ''}: its cards are out"
                if not c.cards.owner_word_on_program_faults:
                    write_whole(c.state / "CLOSED", f"{utc()} {verdict}\n")
                    verdict += " and the door is closed (the crash rule: start nothing, tell the owner, wait for the owner's word)"
        ledger(c, "FAULT", ",".join(map(str, cards)), r.me, verdict)
        return f"{verdict}\nThis program ({r.program}) is out until its fault is found; then `cards.py back program {name}`. Your other programs may go on where the door is open."
    finally:
        if fd is not None:
            os.close(fd)


def run(c: Campaign, r: Run, no_wait: bool, tail: int) -> int:
    if (p := c.state / "out" / f"program-{r.build}-{r.who}-{r.program}").exists():
        raise Refused(f"{r.program} made an Xid line and is out until its fault is found:\n{p.read_text().strip()}")
    if r.seconds > c.cards.longest_s[r.build]:
        raise Refused(f"a run of {r.build} may take at most {c.cards.longest_s[r.build]} s now (cards.longest_s)", 2)
    (c.state / "out").mkdir(parents=True, exist_ok=True)
    if r.sets != ((),):
        xid_lines(c)   # refuses now, not after the wait, where the kernel's log cannot be read
    cards, locks = acquire(c, r, no_wait)
    run_id = f"{time.strftime('%m%dT%H%M%S', time.gmtime())}-{r.build}-{r.who}-{r.tag}-{os.getpid()}"
    locks.append(lock(c.state / "locks" / f"run-{run_id}", True))
    mine = False
    if r.timed and quiet(c) is None:
        write_whole(c.state / "QUIET", json.dumps({"build": r.build, "why": f"{r.tag} is being timed", "utc": utc(), "run": run_id}))
        mine = True
    print(f"cards {','.join(map(str, cards)) or 'none'}, {utc()}", flush=True)
    result = c.state / "out" / f"{run_id}.json"
    hears, says = os.pipe()        # the watcher's number, and at the end the exit code

    def say(n: int) -> None:
        with contextlib.suppress(BrokenPipeError):   # nobody listens any more
            os.write(says, f"{n}\n".encode())
    # The watcher is the child of a child that ends at once, so it does not descend from this process. An agent's tool whose time is over sends SIGTERM to
    # its command and to all that descends from it; the program on the cards must not be ended that way.
    if (between := os.fork()) == 0:
        os.setsid()
        if os.fork():
            os._exit(0)
        say(os.getpid())
        code = 70
        try:
            got = follow(c, r, cards, run_id)
            code = got["exit"]
            write_whole(result, json.dumps(got))
        except BaseException:   # the last stand of a process whose screen may be gone: the words go to the run's file
            with (c.state / "out" / f"{run_id}.log").open("a") as f:
                traceback.print_exc(file=f)
            for i in cards:
                take_out(c, i, f"the door itself failed beside {r.tag} of {r.me}, see out/{run_id}.log")
        finally:
            for i in cards:
                (c.state / "now" / f"card-{i}").unlink(missing_ok=True)
            if mine:
                (c.state / "QUIET").unlink(missing_ok=True)
            (c.state / "locks" / f"run-{run_id}").unlink(missing_ok=True)
            say(code)
            os._exit(code)
    os.waitpid(between, 0)
    for fd in (says, *locks):
        os.close(fd)   # the watcher holds them now
    with os.fdopen(hears) as words:
        watcher = int(words.readline())

        def stop(*_: object) -> None:
            with contextlib.suppress(ProcessLookupError):   # it has ended this very moment
                os.kill(watcher, signal.SIGTERM)
        signal.signal(signal.SIGHUP, signal.SIG_IGN)   # the terminal is closed: that is no word to stop
        for sig in (signal.SIGTERM, signal.SIGINT):
            signal.signal(sig, stop)
        code = int(words.readline() or 70)             # nothing: the watcher itself was ended by force
    log = c.state / "out" / f"{run_id}.log"
    if log.exists():
        for line in log.read_text(errors="replace").splitlines()[-tail:]:
            print(line[:300])
    got = json.loads(result.read_text()) if result.exists() else {"why": "the door itself failed", "seconds": 0, "xid": [], "verdict": ""}
    if got["xid"]:
        print("NEW XID LINE: " + got["verdict"])
    if c.cards.kernel_log is None and cards:
        print("Xid lines NOT CHECKED (cards.kernel_log is null)")
    print(f"EXIT {code} after {got['seconds']} s{' (' + got['why'] + ')' if got['why'] else ''}; all its words: {log}")
    return code


# ---- the other commands ---------------------------------------------------------------------------------------------

def status(c: Campaign) -> int:
    q, shut = quiet(c), closed(c)
    print(f"{utc()}  door {'CLOSED: ' + shut if shut else 'open'}; " + (f"QUIET: {whose(q)} since {q['utc']}: {q['why']}" if q else "nobody measures"))
    for i in c.cards.all:
        words = []
        if (p := c.state / "out" / f"card-{i}").exists():
            words.append("OUT: " + p.read_text().strip())
        if (p := c.state / "own" / f"card-{i}").exists():
            words.append(f"belongs to {p.read_text().strip()}")
        if held(c.state / "locks" / f"card-{i}"):
            with contextlib.suppress(FileNotFoundError):
                n = json.loads((c.state / "now" / f"card-{i}").read_text())
                words.append(f"{n['me']} {n['tag']}, {time.time() - n['began']:.0f} of at most {n['seconds']} s")
            words = words or ["held for somebody who gathers a board"]
        else:
            words.append("free")
        print(f"card {i:<3} board {c.cards.board_of(i)}{' fast' if i in c.cards.fast else ''}  " + "; ".join(words))
    for w in waiting(c):
        print(f"waits    {w['me']} for {w['asks']}, {time.time() - w['since']:.0f} s")
    for p in sorted((c.state / "out").glob("program-*")):
        print(f"program out: {p.name[8:]}: {p.read_text().splitlines()[-1][:160]}")
    return 0


def waiting(c: Campaign) -> list[dict]:
    rows = []
    for p in (c.state / "waiting").glob("*"):
        if held(p):
            with contextlib.suppress(ValueError, FileNotFoundError):
                rows.append(json.loads(p.read_text()))
        else:
            p.unlink(missing_ok=True)
    return sorted(rows, key=lambda w: w["since"])


def watch(c: Campaign, minutes: float, share: float, looks: int | None = None, every: float = 20.0) -> int:
    idle_since: float | None = None
    last = float("-inf")
    while looks is None or looks > 0:
        usable = [i for i in c.cards.all if not (c.state / "out" / f"card-{i}").exists()]
        free = [i for i in usable if not held(c.state / "locks" / f"card-{i}")]
        now = time.monotonic()
        idle_since = (idle_since or now) if usable and len(free) >= share * len(usable) and not quiet(c) else None
        if idle_since is not None and now - idle_since >= minutes * 60 and now - last > 600:
            last = now
            print(f"{utc()} {len(free)} of {len(usable)} cards idle for {minutes:g} minutes ({', '.join(map(str, free))}); waiting: {', '.join(w['me'] + ' ' + w['asks'] for w in waiting(c)) or 'nobody'}", flush=True)
        looks = None if looks is None else looks - 1
        time.sleep(every)
    return 0


def groups_of(topology: str) -> list[tuple[int, ...]]:
    """Cards joined by NVLink, from `nvidia-smi topo -m`. Without any NVLink all cards make one group."""
    rows = [x.split() for x in re.sub(r"\x1b\[[0-9;]*m", "", topology).splitlines() if re.match(r"\s*GPU\d+\s", x)]
    rows = [x for x in rows if "X" in x]   # not the head line: a card's own row has an X where it meets itself
    near = {i: {j for j, w in enumerate(x[1:len(rows) + 1]) if w.startswith("NV")} for i, x in enumerate(rows)}
    if not any(near.values()):
        return [tuple(near)] if near else []
    groups, left = [], set(near)
    while left:
        todo, group = [min(left)], set()
        while todo:
            i = todo.pop()
            if i not in group:
                group.add(i)
                todo += near[i]
        groups.append(tuple(sorted(group)))
        left -= group
    return groups


def note_health(c: Campaign) -> None:
    """Today's health is the measure from now on. An older record is kept beside it: it says what the cards were like when the work began."""
    cards = read_cards(c, c.cards.all)
    c.state.mkdir(parents=True, exist_ok=True)
    with contextlib.suppress(FileNotFoundError):
        (c.state / "baseline.json").rename(c.state / f"baseline-until-{utc().replace(':', '')}.json")
    write_whole(c.state / "baseline.json", json.dumps([{"index": x.index, "place": x.place, "errors": x.errors, "width": x.width} for x in cards.values()], indent=1) + "\n")
    print(f"the cards' health today is in {c.state / 'baseline.json'}: " + "; ".join(f"card {x.index} errors {x.errors[0]}, retired pages {x.errors[1] + x.errors[2]}, {x.width} lanes" for x in cards.values()))


def compare_health(c: Campaign) -> int:
    before, now = baseline(c), read_cards(c, c.cards.all)
    since = time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime((c.state / "baseline.json").stat().st_mtime))
    worse = [words for x in now.values() if (words := unwell(x, before.get(x.index)))]
    print("\n".join(worse) if worse else f"all {len(now)} cards are as well as on {since}")
    return 9 if worse else 0


def setup(file: Path, state: str, smi: str, log: str) -> int:
    if file.exists():
        raise Refused(f"{file} exists; change it by hand, then `cards.py healthy --take`", 2)
    r = subprocess.run([*smi.split(), "topo", "-m"], capture_output=True, text=True)
    groups = groups_of(r.stdout)
    if r.returncode or not groups:
        raise Refused(f"`{smi} topo -m` shows no cards: {(r.stdout + r.stderr).strip()[:200]}")
    boards = {chr(65 + n): list(g) for n, g in enumerate(groups)}
    settings = {"state": state, "cards": {"boards": boards, "fast": [], "builds": ["main"], "seats": 3, "longest_s": {"main": 290}, "heat_stop_c": 80, "empty_mib": 50, "drain_s": 5,
                                          "owner_word_on_program_faults": "", "nvidia_smi": smi.split(), "kernel_log": log.split() if log != "none" else None}}
    file.write_text(json.dumps(settings, indent=2) + "\n")
    c = load(file)
    c.state.mkdir(parents=True, exist_ok=True)
    print(f"wrote {file}: " + "; ".join(f"board {n}: {', '.join(map(str, b))}" for n, b in boards.items()) + ". Read it, name the fast cards and the builds, then try: cards.py run -- bash -c 'echo my card: $CARDS'")
    note_health(c)
    xid_lines(c)
    return 0


def self_test() -> int:
    bad = 0

    def same(name: str, got: object, want: object) -> None:
        nonlocal bad
        bad += got != want
        print(f"{'ok  ' if got == want else 'FAIL'} {name}: {got}" + ("" if got == want else f", want {want}"))

    two = "\tGPU0\tGPU1\tGPU2\tGPU3\tCPU Affinity\nGPU0\t X \tNV2\tSYS\tSYS\t0-7\nGPU1\tNV2\t X \tSYS\tSYS\t0-7\nGPU2\tSYS\tSYS\t X \tNV1\t0-7\nGPU3\tSYS\tSYS\tNV1\t X \t0-7\n"
    same("two boards of two", groups_of(two), [(0, 1), (2, 3)])
    same("no NVLink is one group", groups_of(two.replace("NV2", "PIX").replace("NV1", "PHB")), [(0, 1, 2, 3)])
    same("one card", groups_of("\tGPU0\tCPU Affinity\nGPU0\t X \t0-7\n"), [(0,)])
    same("the kernel's and nvidia-smi's name of a place", place_of("00000000:1E:00.0"), place_of("0000:1e:00"))
    before = Card(3, "0:1e:00", 0, None, (0, 1, 0), False, 16)
    same("as at setup", unwell(Card(3, "0:1e:00", 9000, 60, (0, 1, 0), False, 16), before), "")
    same("a new retired page", unwell(Card(3, "0:1e:00", 0, 60, (0, 1, 1), False, 16), before), "card 3: pages retired for double errors 0 -> 1")
    same("a narrower link", unwell(Card(3, "0:1e:00", 0, 60, (0, 1, 0), False, 8), before), "card 3: its link has 8 lanes, 16 at setup")
    print("cards self-test:", "PASS" if not bad else f"{bad} FAILED")
    return 1 if bad else 0


def program_of(command: list[str]) -> str:
    """The word that names the test: the script, not the interpreter in front of it."""
    words = [w for w in command if not w.startswith("-") and "=" not in w]
    names = [Path(w).name for w in words]
    while len(names) > 1 and re.fullmatch(r"env|bash|sh|nice|numactl|timeout|taskset|python[\d.]*|\d+[smh]?", names[0]):
        names.pop(0)
    return re.sub(r"[^A-Za-z0-9._-]", "_", names[0]) if names else "command"


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        return self_test()
    if not argv:
        print(__doc__)
        return 2
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--campaign", help="the settings file (default $VOLTA_CAMPAIGN or ./campaign.json)")
    sub = p.add_subparsers(dest="do", required=True)
    a = sub.add_parser("setup")
    a.add_argument("file", type=Path)
    a.add_argument("--state", required=True)
    a.add_argument("--nvidia-smi", default="nvidia-smi")
    a.add_argument("--kernel-log", default="journalctl -k -b -q --no-pager -o short-iso-precise", help="a command, or `none` (then faults go unseen)")
    a = sub.add_parser("healthy", help="is every card as well as at setup?")
    a.add_argument("--take", action="store_true", help="today's health is the new measure; the old record is kept")
    a = sub.add_parser("run")
    for name, default in (("--cards", "any"), ("--build", ""), ("--who", ""), ("--tag", ""), ("--tool", "")):
        a.add_argument(name, default=default)
    a.add_argument("--seconds", type=int, default=0)
    a.add_argument("--tail", type=int, default=60)
    a.add_argument("--timed", action="store_true")
    a.add_argument("--no-wait", action="store_true")
    a.add_argument("command", nargs=argparse.REMAINDER)
    sub.add_parser("status")
    a = sub.add_parser("give")
    a.add_argument("card", type=int)
    a.add_argument("to")
    a = sub.add_parser("share")
    a.add_argument("card", type=int)
    a = sub.add_parser("quiet")
    a.add_argument("state", choices=("on", "off"))
    a.add_argument("--build", default="")
    a.add_argument("--nobody", action="store_true")
    a.add_argument("--why", default="a bench")
    a = sub.add_parser("back")
    a.add_argument("kind", choices=("program", "card"))
    a.add_argument("name")
    a = sub.add_parser("open")
    a.add_argument("words", nargs="+")
    a = sub.add_parser("watch")
    a.add_argument("--minutes", type=float, default=3)
    a.add_argument("--share", type=float, default=0.5)
    o = p.parse_args(argv)
    try:
        if o.do == "setup":
            return setup(o.file.resolve(), o.state, o.nvidia_smi, o.kernel_log)
        c = load(o.campaign)
        first = c.cards.builds[0]
        if o.do == "run":
            command = o.command[1:] if o.command[:1] == ["--"] else o.command
            if not command:
                raise Refused("no command after --", 2)
            build = o.build or first
            if build not in c.cards.builds:
                raise Refused(f"no build {build} in cards.builds ({', '.join(c.cards.builds)})", 2)
            who, program = o.who or getpass.getuser(), program_of(command)
            tag = o.tag or re.sub(r"[^A-Za-z0-9_-]", "-", program)
            if not re.fullmatch(r"[A-Za-z0-9_-]+", who + tag) or o.tool not in ("", "memcheck", "racecheck", "synccheck"):
                raise Refused("--who and --tag take letters, numbers, - and _; --tool memcheck, racecheck or synccheck", 2)
            asks, sets = sets_for(c, o.cards)
            return run(c, Run(build, who, tag, asks, sets, o.seconds or c.cards.longest_s[build], o.timed, o.tool, tuple(command), program), o.no_wait, o.tail)
        if o.do == "healthy":
            if not o.take and (c.state / "baseline.json").exists():
                return compare_health(c)
            note_health(c)      # also the first time, when the settings were written by hand and nothing is there to compare with
        elif o.do == "status":
            return status(c)
        elif o.do == "watch":
            return watch(c, o.minutes, o.share)
        elif o.do in ("give", "share"):
            if o.card not in c.cards.all:
                raise Refused(f"no card {o.card} in the settings", 2)
            own = c.state / "own" / f"card-{o.card}"
            own.parent.mkdir(parents=True, exist_ok=True)
            if o.do == "give":
                if not re.fullmatch(r"[a-z0-9-]+/[A-Za-z0-9_-]+", o.to) or o.to.split("/")[0] not in c.cards.builds:
                    raise Refused(f"give a card to BUILD/WHO, with a build of cards.builds ({', '.join(c.cards.builds)})", 2)
                write_whole(own, o.to + "\n")
            else:
                own.unlink(missing_ok=True)
            ledger(c, o.do.upper(), str(o.card), "-", o.to if o.do == "give" else "for everybody")
            print(f"card {o.card} " + (f"belongs to {o.to}" if o.do == "give" else "is there for everybody"))
        elif o.do == "quiet" and o.state == "on":
            c.state.mkdir(parents=True, exist_ok=True)
            if o.nobody and o.build:
                raise Refused("--nobody lets no build in: leave --build out", 2)
            if (o.build or first) not in c.cards.builds:
                raise Refused(f"no build {o.build} in cards.builds", 2)
            while o.nobody and (q := quiet(c)) and q["run"]:   # a --timed run ends by itself, and takes its note away
                time.sleep(0.5)
            if q := quiet(c):
                raise Refused(f"already: {whose(q)} since {q['utc']} ({q['why']})")
            build = "" if o.nobody else o.build or first
            write_whole(c.state / "QUIET", json.dumps({"build": build, "why": o.why, "utc": utc(), "run": ""}))
            ledger(c, "QUIET", "all", build or "nobody", o.why)
            still = lambda: [i for i in c.cards.all if held(c.state / "locks" / f"card-{i}")]
            if o.nobody:   # a run holds its cards' locks from before it asks a last time until it is over: none held now, none comes
                while still():
                    time.sleep(0.5)
                print(f"quiet: every card is free since {utc()}, and nothing starts")
                return 0
            busy = still()
            print(f"quiet: nothing starts now but the --timed runs of {o.build or first}. " + (f"Still running, to its own end: cards {', '.join(map(str, busy))} (a --timed run waits for them)" if busy else "Every card is free."))
        elif o.do == "quiet":
            (c.state / "QUIET").unlink(missing_ok=True)
            ledger(c, "QUIET OFF", "all", "-", "")
            print("quiet is over: the cards are open to everybody again")
        elif o.do == "back":
            p_out = c.state / "out" / f"{o.kind}-{o.name}"
            if not p_out.exists():
                raise Refused(f"no {o.kind} {o.name} is out (see `cards.py status`)", 2)
            still = unwell(read_cards(c, (int(o.name),))[int(o.name)], baseline(c).get(int(o.name))) if o.kind == "card" else ""
            if still:
                raise Refused(f"{still}. It would leave the line again. When the owner accepts the card as it is: `cards.py healthy --take`, then this once more")
            ledger(c, "BACK", o.name if o.kind == "card" else "-", "-", f"{o.kind} {o.name}; it was out for: {p_out.read_text().strip()[:200]}")
            p_out.unlink()
            print(f"{o.kind} {o.name} is back in the line")
        elif o.do == "open":
            why = closed(c)
            (c.state / "CLOSED").unlink(missing_ok=True)
            ledger(c, "OPEN", "all", "owner", f"{' '.join(o.words)} (it was closed for: {why or 'nothing'})")
            print("the door is open" + (f"; cards still out: {', '.join(x.name[5:] for x in sorted((c.state / 'out').glob('card-*')))}" if list((c.state / "out").glob("card-*")) else ""))
        return 0
    except (Refused, SettingsError) as e:
        print(f"REFUSED: {e}")
        return e.code if isinstance(e, Refused) else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
