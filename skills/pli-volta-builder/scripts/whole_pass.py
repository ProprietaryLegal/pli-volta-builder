#!/usr/bin/env python3
"""whole_pass.py RECORDING.sqlite [options] : where one whole pass of the server spends its time, program by program, and what of it could be saved.

  nsys profile -t cuda --cuda-graph-trace=node -s none --cpuctxsw=none -o PASS  SERVER OR TIMER ...     records (through the door, like every test)
  nsys export -t sqlite -o PASS.sqlite PASS.nsys-rep                                                    makes the file that is read here

  --work WORK.json     what the programs have to do, so that each stands beside what the card allows and the list is ranked by what could be saved:
                         {"card": {"sms": 80, "mhz": 1300, "read_gb_s": 868},
                          "programs": {"multiply_tall": {"multiply_adds": 1.3e12, "bytes": 3.1e9}, "gather": {"bytes": 2.0e8}}}
                       For each part of a program's name: what ALL its launches in ONE pass on ONE card (of those it runs on) must do at least,
                       worked out from the model (rows x columns x depth x layers; bytes read and written). The card's figures:
                       probes/volta_probe.cu; mhz is what it holds at work under its power limit, not what is printed on it
  --waits A,B          programs that wait for other cards (parts of their names): their time is told apart, and the card that waits least is named:
                       it is the one the others wait for
  --against OLD.sqlite the same pass of the build before: what became shorter, and what nobody touched and became longer all the same
  --begins NAME        the pass begins with this program; for passes that follow each other without a pause
  --pause MS           a pass is a stretch without a pause of so many ms on all cards (default 1);   --pass N: the N-th from the end (default 1)
  --unrecorded MS      how long the same pass takes when nobody records: what the recorder itself costs
  --list CARD          every launch of the pass on that card, in order: begin, nothing before it, time, grid, registers
  --processes own|same several processes ran on what each of them calls card 0, and a recording does not say whether that is one card. own: each was
                       shown cards of its own (CUDA_VISIBLE_DEVICES), and they are numbered anew; same: they share it. Asked for only then

How the time is given out, on each card: a moment in which several programs run is shared by them (what waits gets only what nobody else uses); one
in which only a copy or a memory-set runs is "copies alone"; one in which nothing runs stands before the program that comes next. The table is the
mean of all cards. So the lines add up to the pass, and a program is not made to look long by what ran beside it. Its share of what the card allows
("there") is of the time it was on the card, alone or not. One that ran on some of the cards only, or beside others, is told below the table.
"6.4 by 2": the program's longest launch has 6.4 blocks for each SM, and two fit there at once. That is 3.2 rounds, and the last one is paid whole.
Exit: 0 read, 2 usage, 3 INCONCLUSIVE: nothing recorded, a program that would have been faster than the card can be, or --processes is missing.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sqlite3
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

MULTIPLY_ADDS = 512         # FP16 multiply-adds that the tensor cores of one Volta SM do in a clock (references/volta-facts.md)
WARPS, REGISTERS, SHARED = 64, 65536, 98304                 # what one Volta SM has room for at once


class Nothing(Exception):
    """The recording cannot answer; the text says why."""


class Wrong(Exception):
    """The question does not fit the recording; the text says why."""


@dataclass(frozen=True)
class Event:
    card: int
    start: int              # nanoseconds
    end: int
    name: str
    program: bool           # else a copy or a memory-set
    shape: str = ""
    blocks: int = 0
    at_once: int = 0        # blocks that one SM has room for

    @property
    def ns(self) -> int:
        return self.end - self.start


@dataclass
class Card:
    programs: dict[str, float] = field(default_factory=lambda: defaultdict(float))      # milliseconds, shared where several run
    on: dict[str, float] = field(default_factory=lambda: defaultdict(float))            # it ran, alone or beside others
    before: dict[str, float] = field(default_factory=lambda: defaultdict(float))        # nothing ran, and then this one came
    times: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    copies: float = 0
    nothing: float = 0
    launches: int = 0


class Row(NamedTuple):
    """One program in the mean of all cards, in ms."""
    times: float = 0
    ms: float = 0           # its part of the pass, shared with what ran beside it
    gap: float = 0          # nothing ran, and then it came
    on: float = 0           # on the card, alone or beside others
    cards: int = 0          # how many of the cards it ran on


def short(name: str) -> str:
    """`void read<(int)8, float>(const float *, int)` is read<8,float>."""
    name = re.sub(r"(?:\(anonymous namespace\)|<unnamed>)::", "", name)
    name = re.sub(r"\([\w: ]+\)(?=-?\d)", "", name)               # (int)8 and (Kind)1
    depth = 0
    for i, c in enumerate(name):
        depth += (c == "<") - (c == ">" and name[i - 1] != "-")
        if c == "(" and depth == 0:
            name = name[:i]
            break
    depth, begin = 0, 0
    for i, c in enumerate(name):                # what stands before the last space outside <> is the type it gives back
        depth += (c == "<") - (c == ">")
        if c == " " and depth == 0:
            begin = i + 1
    return name[begin:].replace(" ", "") or "?"


def at_once(threads: int, registers: int, shared: int) -> int:
    """Blocks of this kind that an SM holds together: a warp takes 32 registers for each of a thread, given out in eights, on one of four schedulers."""
    warps = (threads + 31) // 32
    each = REGISTERS // 4 // (32 * (max(registers, 1) + 7 & ~7))
    return max(1, min(4 * min(WARPS // 4, each) // warps, SHARED // shared if shared else WARPS))


def read(file: Path, processes: str | None) -> tuple[list[Event], str]:
    """All that ran; and, where the processes' own cards were numbered anew, a line that says which is which."""
    if not file.is_file():
        raise Wrong(f"there is no file {file}")
    db = sqlite3.connect(f"file:{file}?mode=ro", uri=True)
    try:
        tables = {n for (n,) in db.execute("select name from sqlite_master where type='table'")}
        events: list[Event] = []
        seats = sorted({seat for t in tables & {f"CUPTI_ACTIVITY_KIND_{kind}" for kind in ("KERNEL", "MEMCPY", "MEMSET")} for seat in db.execute(f"select distinct ifnull(globalPid, 0), deviceId from {t}")})
        numbers = [card for _, card in seats]
        twice = [card for card in sorted(set(numbers)) if numbers.count(card) > 1]
        if twice and processes is None:
            raise Nothing(f"{numbers.count(twice[0])} processes ran on what each of them calls card {twice[0]}, and a recording does not say whether that is one card. "
                          "Each was shown cards of its own (CUDA_VISIBLE_DEVICES): --processes own. They share it: --processes same")
        anew = bool(twice) and processes == "own"
        at = {seat: i if anew else seat[1] for i, seat in enumerate(seats)}
        if "CUPTI_ACTIVITY_KIND_KERNEL" in tables:
            names = {i: short(v) for i, v in db.execute("select id, value from StringIds where id in (select demangledName from CUPTI_ACTIVITY_KIND_KERNEL)")}
            for process, card, start, end, name, blocks, threads, registers, shared in db.execute(
                    "select ifnull(globalPid, 0), deviceId, start, end, demangledName, gridX * gridY * gridZ, blockX * blockY * blockZ, registersPerThread, staticSharedMemory + dynamicSharedMemory from CUPTI_ACTIVITY_KIND_KERNEL"):
                events.append(Event(at[process, card], start, end, names[name], True, f"{blocks} blocks of {threads}, {registers} registers", blocks, at_once(threads, registers, shared)))
        for table, words in (("MEMCPY", "a copy"), ("MEMSET", "a memory-set")):
            if f"CUPTI_ACTIVITY_KIND_{table}" in tables:
                events += [Event(at[process, card], start, end, words, False, f"{size} bytes") for process, card, start, end, size in db.execute(f"select ifnull(globalPid, 0), deviceId, start, end, bytes from CUPTI_ACTIVITY_KIND_{table}")]
        if not any(e.program for e in events):
            whole = "CUPTI_ACTIVITY_KIND_GRAPH_TRACE" in tables and db.execute("select count(*) from CUPTI_ACTIVITY_KIND_GRAPH_TRACE").fetchone()[0]
            raise Nothing("no program ran in it" + (", only recorded graphs, each seen as one block: record with --cuda-graph-trace=node" if whole else ""))
    except sqlite3.DatabaseError as e:
        raise Nothing(f"{file} is no recording that nsys exported as sqlite ({e})") from e
    finally:
        db.close()
    return sorted(events, key=lambda e: (e.start, e.end)), ", ".join(f"card {i} is card {card} of process {process >> 24 & 0xFFFFFF}" for i, (process, card) in enumerate(seats)) if anew else ""


def stretches(events: list[Event], pause: float) -> list[list[Event]]:
    out: list[list[Event]] = []
    upto = 0
    for e in events:
        if not out or e.start - upto >= pause * 1e6:
            out.append([])
        out[-1].append(e)
        upto = max(upto, e.end)
    return out


def the_pass(events: list[Event], pause: float, begins: str | None, which: int) -> tuple[list[Event], str]:
    if begins is None:
        parts = stretches(events, pause)
        if which > len(parts):
            raise Wrong(f"there are {len(parts)} stretches without a pause of {pause:g} ms, not {which}")
        note = f"stretch {len(parts) - which + 1} of {len(parts)} without a pause of {pause:g} ms" if len(parts) > 1 else f"the recording holds no pause of {pause:g} ms: this is all of it. Several passes in it? --begins NAME"
        return parts[-which], note
    starts, after = [], []              # of the pass on each card, and of the one behind it
    for card in sorted({e.card for e in events}):
        run = [e for e in events if e.card == card and e.program]
        mine = [e.start for i, e in enumerate(run) if begins in e.name and (i == 0 or begins not in run[i - 1].name)]
        if len(mine) < which:
            raise Wrong(f"no program whose name holds {begins!r} runs on card {card}" if not mine else f"card {card} begins with {begins!r} {len(mine)} times, not {which}")
        starts.append(mine[-which])
        after += mine[len(mine) - which + 1:][:1]
    chosen = [e for e in events if e.start >= min(starts) and (not after or e.start < min(after))]
    return stretches(chosen, pause)[0], f"the last pass that begins with {begins!r}" if which == 1 else f"pass {which} from the end that begins with {begins!r}"


def give_out(events: list[Event], begin: int, end: int, waits: list[str]) -> Card:
    """Every moment of one card, from `begin` to `end` of the pass, given to what ran in it."""
    card = Card(launches=len(events))
    waiting = lambda e: any(w in e.name for w in waits)
    for e in events:
        if e.program:
            card.times[e.name] += 1
    marks = sorted({begin, end, *(e.start for e in events), *(e.end for e in events)})
    running: list[Event] = []
    rest, nothing = list(events), 0.0
    for a, b in zip(marks, marks[1:]):
        running = [e for e in running if e.end > a]
        while rest and rest[0].start <= a:
            e = rest.pop(0)
            if e.program and nothing:
                card.before[e.name] += nothing
                nothing = 0.0
            if e.end > a:
                running.append(e)
        ms, programs = (b - a) * 1e-6, [e for e in running if e.program]
        for name in {e.name for e in programs}:
            card.on[name] += ms
        if at_work := [e for e in programs if not waiting(e)] or programs:
            for e in at_work:
                card.programs[e.name] += ms / len(at_work)
        elif running:
            card.copies += ms
        else:
            card.nothing += ms
            nothing += ms
    return card


def limits(file: Path, names: set[str]) -> tuple[dict[str, float], float]:
    """For each program that the file knows: the least time, in ms, that the card allows for its work. And how many SMs the card has."""
    d = json.loads(file.read_text())
    sms, mhz, speed = (float(d["card"][k]) for k in ("sms", "mhz", "read_gb_s"))
    out: dict[str, float] = {}
    for part, work in d["programs"].items():
        if unknown := set(work) - {"multiply_adds", "bytes"}:
            raise Wrong(f"{part}: {min(unknown)} is not known; a program has multiply_adds, bytes or both")
        mine = {n for n in names if part in n}
        if not mine:
            raise Wrong(f"{part!r} is in the name of no program of this pass")
        if len(mine) > 1 or mine & set(out):
            raise Wrong(f"{part!r} is in the names of {len(mine)} programs, or another part names the same one: {', '.join(sorted(mine))}. One part, one program")
        out[mine.pop()] = max(work.get("multiply_adds", 0) / (sms * MULTIPLY_ADDS * mhz * 1e3), work.get("bytes", 0) / (speed * 1e6))
    return out, sms


def number(x: float) -> str:
    return f"{x:.0f}" if x == int(x) else f"{x:.1f}"


def cards_of(events: list[Event], waits: list[str]) -> tuple[dict[int, Card], float]:
    begin, end = events[0].start, max(e.end for e in events)
    return {c: give_out([e for e in events if e.card == c], begin, end, waits) for c in sorted({e.card for e in events})}, (end - begin) * 1e-6


def mean(cards: dict[int, Card]) -> tuple[dict[str, Row], float, float]:
    """Each program in the mean of the cards; then copies alone and nothing at all."""
    each, n = cards.values(), len(cards)
    return ({name: Row(*(sum(part.get(name, 0) for part in parts) / n for parts in ([c.times for c in each], [c.programs for c in each], [c.before for c in each], [c.on for c in each])), sum(name in c.times for c in each))
             for name in {name for c in each for name in c.times}}, sum(c.copies for c in each) / n, sum(c.nothing for c in each) / n)


def show(cards: dict[int, Card], whole: float, note: str, waits: list[str], work: Path | None, unrecorded: float | None, longest: dict[str, Event]) -> int:
    print(f"pass of {whole:.3f} ms on {len(cards)} card{'s' * (len(cards) > 1)} ({note})")
    if unrecorded:
        print(f"without the recorder {unrecorded:g} ms: the recorder itself takes {100 * (whole / unrecorded - 1):.1f} %")
    print(f"\n{'card':<6}{'programs':>10}{'copies alone':>14}{'nothing runs':>14}{'of it waiting':>15}{'launches':>10}   (ms)")
    waited = {c: sum(ms for name, ms in x.programs.items() if any(w in name for w in waits)) for c, x in cards.items()}
    for c, x in cards.items():
        print(f"{c:<6}{sum(x.programs.values()):>10.3f}{x.copies:>14.3f}{x.nothing:>14.3f}{waited[c]:>15.3f}{x.launches:>10}")
    if waits and len(cards) > 1:
        least = min(waited, key=lambda c: waited[c])
        print(f"card {least} waits least ({waited[least]:.3f} ms, the others up to {max(waited.values()):.3f}): the others wait for it. The same card in every pass: look at its clock, then at its share")
    table, copies, nothing = mean(cards)
    if unseen := [w for w in waits if not any(w in n for n in table)]:
        raise Wrong(f"{unseen[0]!r} (--waits) is in the name of no program of this pass")
    table = {n: x for n, x in table.items() if not any(w in n for w in waits)}
    least_ms, sms = limits(work, set(table)) if work else ({}, 0.0)
    least_ms = {n: ms * table[n].cards / len(cards) for n, ms in least_ms.items()}       # the work is that of one card, the table the mean of all
    wide = max(map(len, table), default=0) + 2
    head = f"{'program':<{wide}}{'times':>7}{'ms':>10}{'before it':>11}"
    if least_ms:
        print(f"\nRanked by what could be saved, mean of the cards, ms\n{head}{'the card':>10}{'there':>7}{'to save':>12}   blocks an SM")
        for n in sorted(least_ms, key=lambda n: least_ms[n] - table[n].ms - table[n].gap):
            x, e = table[n], longest[n]
            print(f"{n:<{wide}}{number(x.times):>7}{x.ms:>10.3f}{x.gap:>11.3f}{least_ms[n]:>10.3f}{100 * least_ms[n] / x.on:>5.0f} %{x.ms + x.gap - least_ms[n]:>12.3f}{e.blocks / sms:>9.1f} by {e.at_once}")
        for n in least_ms:
            x, there = table[n], len(cards) / table[n].cards
            if there > 1:
                print(f"{n}: on {x.cards} of the {len(cards)} cards only. There it takes {x.ms * there:.3f} ms, and {(x.ms + x.gap - least_ms[n]) * there:.3f} could be saved")
            if x.on > 1.001 * x.ms:
                print(f"{n}: beside others. It was on the card for {x.on * there:.3f} ms and was given {x.ms * there:.3f} of them; what could be saved there, only all of them together tell (--list CARD)")
        for n in least_ms:
            if (rounds := longest[n].blocks / sms / longest[n].at_once) > 1 and (share := rounds / math.ceil(rounds)) < 0.95:
                print(f"{n}: {rounds:.1f} rounds of blocks take the time of {math.ceil(rounds)}, so it can reach about {100 * share:.0f} % of the limit (references/kernel-building.md, \"A product\")")
    if others := {n: x for n, x in table.items() if n not in least_ms}:
        print(f"\n{f'no limit was given for these: ' if least_ms else 'no limit was given (--work), so this says where the time is, not what of it could be saved: '}{sum(x.ms + x.gap for x in others.values()):.3f} ms\n{head}")
        for n, x in sorted(others.items(), key=lambda kv: -kv[1].ms - kv[1].gap):
            print(f"{n:<{wide}}{number(x.times):>7}{x.ms:>10.3f}{x.gap:>11.3f}")
    print(f"\nbeside the programs: copies alone {copies:.3f} ms, nothing at all {nothing:.3f} ms")
    if early := [n for n in least_ms if table[n].on < 0.9 * least_ms[n]]:
        print(f"INCONCLUSIVE: {', '.join(early)}: faster than the card can be. The work given is not what it did, or the clock is not what the card held")
        return 3
    return 0


def compare(old: tuple[dict[int, Card], float], new: tuple[dict[int, Card], float]) -> int:
    (a, a_copies, a_nothing), (b, b_copies, b_nothing) = mean(old[0]), mean(new[0])
    print(f"the pass: {old[1]:.3f} ms before, {new[1]:.3f} ms now, {new[1] - old[1]:+.3f}   ({len(old[0])} and {len(new[0])} cards, their mean; ms)")
    lines = [(n, a.get(n, Row()), b.get(n, Row())) for n in set(a) | set(b)]
    lines += [("(copies alone)", Row(ms=a_copies), Row(ms=b_copies)), ("(nothing runs)", Row(ms=a_nothing), Row(ms=b_nothing))]
    wide = max(len(n) for n, _, _ in lines) + 2
    print(f"\n{'program':<{wide}}{'times':>7}{'before':>10}{'times':>7}{'now':>10}{'change':>10}")
    for n, x, y in sorted(lines, key=lambda line: -abs(line[2].ms - line[1].ms)):
        print(f"{n:<{wide}}{number(x.times):>7}{x.ms:>10.3f}{number(y.times):>7}{y.ms:>10.3f}{y.ms - x.ms:>+10.3f}")
    print("\nLonger although nobody touched it? It finds other things in the caches now: its own text (machine_code.py), its inputs, lines that others wrote.")
    return 0


def every_launch(events: list[Event], card: int) -> int:
    mine = [e for e in events if e.card == card]
    if not mine:
        raise Wrong(f"card {card} did nothing in this pass")
    begin = upto = mine[0].start
    print(f"{'at ms':>9}{'nothing':>9}{'ms':>9}")
    for e in mine:
        print(f"{(e.start - begin) * 1e-6:>9.3f}{max(0, e.start - upto) * 1e-6:>9.3f}{(e.end - e.start) * 1e-6:>9.3f}   {e.shape:<38} {e.name}")
        upto = max(upto, e.end)
    return 0


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    p = argparse.ArgumentParser(description="Where a whole pass goes. The full text: whole_pass.py without arguments.")
    p.add_argument("recording", type=Path)
    p.add_argument("--work", type=Path)
    p.add_argument("--waits", default="")
    p.add_argument("--against", type=Path)
    p.add_argument("--begins")
    p.add_argument("--pause", type=float, default=1.0)
    p.add_argument("--pass", dest="which", type=int, default=1)
    p.add_argument("--unrecorded", type=float)
    p.add_argument("--list", dest="listed", type=int, metavar="CARD")
    p.add_argument("--processes", choices=("own", "same"))
    a = p.parse_args(argv)
    if a.pause <= 0 or a.which < 1:
        p.error("--pause is above 0, --pass is 1 or more")
    waits = [w for w in a.waits.split(",") if w]
    try:
        recorded, which_is_which = read(a.recording, a.processes)
        events, note = the_pass(recorded, a.pause, a.begins, a.which)
        if which_is_which:
            print(which_is_which)
        if a.listed is not None:
            return every_launch(events, a.listed)
        cards, whole = cards_of(events, waits)
        longest: dict[str, Event] = {}
        for e in (e for e in events if e.program):
            longest[e.name] = max(e, longest.get(e.name, e), key=lambda e: e.ns)
        if a.against:
            before, _ = the_pass(read(a.against, a.processes)[0], a.pause, a.begins, a.which)
            return compare(cards_of(before, waits), (cards, whole))
        return show(cards, whole, note, waits, a.work, a.unrecorded, longest)
    except Nothing as e:
        print(f"INCONCLUSIVE: {e}")
        return 3
    except (Wrong, OSError, ValueError, KeyError) as e:
        print(f"cannot answer: {e if not isinstance(e, KeyError) else f'the field {e} is missing'}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
