#!/usr/bin/env python3
"""by_turns.py : old and new by turns on the same cards, lap after lap, and then the word: is the new one faster, or is it noise?

  by_turns.py run --old 'COMMAND' --new 'COMMAND' --figures REGEX [options]
      Runs both, once to warm up, then --laps times (default 4) in changing order: old new | new old | old new | ... It needs the cards for the
      whole time, so it runs INSIDE the door:   cards.py run --cards fast --timed --seconds 290 -- by_turns.py run ...
      A COMMAND is one program, one replayed layer, one round or a whole server with its timer: anything that prints its figures and ends.
        --figures REGEX    how a figure looks in what the program prints. The group `value` is the number, or the only group; with a group `name`
                           each line is a figure of its own:   'round (?P<name>\\S+) +(?P<value>[\\d.]+) ms'
                           A figure that a run prints several times counts with its middle one
        --more-is-better   tokens a second and the like; without it less is better (milliseconds)
        --same REGEX       what must be the same in every run, such as the sum over the answers: a chat that repeats itself is quick to guess
        --built OLD NEW    the two files or folders that make the difference. Do they hold the same bytes, nothing is run
        --floor NAME=MS    the least time the card allows for that figure (references/kernel-building.md, "What the card allows"); may come several
                           times, and not with --more-is-better
        --warm N           runs of each that are thrown away (default 1; 0 for a program that warms itself up)
        --out DIR          each run's words, laps.json, and at the end the file END (default: ./by-turns-TIME). Who waits, waits for END
  by_turns.py judge --old 353.1,352.8,353.4 --new 349.2,349.5,349.1 [--floor 214] [--more-is-better]
      The same word on laps that are there already: the n-th old and the n-th new one belong together.

The word:
  SHOWN FASTER   in every lap the new one is better by more than the spread (most minus least) of the old one. There is no percentage: 0.3 % that
                 shows itself in every lap goes in
  SHOWN SLOWER   the same the other way round
  NOT SHOWN      anything else: no gain until it is shown, and no loss either. More work inside a lap makes the spread smaller; more laps do not
  INCONCLUSIVE   a lap or a figure is missing, the answers differ, or a lap is more than 10 % below the floor: work was left out
A program alone is one thing, the round another: what wins here in a loop of its own can lose there. So the last word has the whole round.
Exit: 0 decided (also NOT SHOWN), 1 a run ended with an error, 2 usage, 3 INCONCLUSIVE or REFUSED. No packages; Linux.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import NoReturn

SIDES = ("old", "new")


def word(old: list[float], new: list[float], floor: float | None = None, more: bool = False) -> tuple[str, str]:
    if len(old) != len(new) or len(old) < 3:
        return "INCONCLUSIVE", f"INCONCLUSIVE: it takes three or more laps, each with an old and a new figure (got {len(old)} and {len(new)})"
    spread = max(old) - min(old)
    if spread == 0:
        return "INCONCLUSIVE", "INCONCLUSIVE: every old lap has the very same figure: they are rounded too far to show anything"
    if floor and min(old + new) < 0.9 * floor:
        return "INCONCLUSIVE", f"INCONCLUSIVE: a lap of {min(old + new):g} is faster than the card can be ({floor:g}): work was left out, the data was warm, or a launch failed"
    won = [n - o if more else o - n for o, n in zip(old, new)]
    said = "SHOWN FASTER" if min(won) > spread else "SHOWN SLOWER" if max(won) < -spread else "NOT SHOWN"
    middle, before = statistics.median(won), statistics.median(old)
    text = (f"{said}: median {before:g} -> {statistics.median(new):g}, {'gains' if more else 'saves'} {middle:.4g} ({100 * middle / before:.2f} %) a lap; "
            f"least {min(won):.4g}, most {max(won):.4g}; spread of the old one {spread:.4g}")
    if floor:
        text += f"; the new one is at {100 * floor / statistics.median(new):.0f} % of what the card allows ({floor:g})"
    if said == "NOT SHOWN" and middle > 0:
        text += f"; {'more' if more else 'shorter'} in {sum(x > 0 for x in won)} of {len(won)} laps"
    return said, text


def bytes_of(place: Path) -> str:
    """One number for a file, or for all files below a folder and their names."""
    files = sorted(f for f in place.rglob("*") if f.is_file()) if place.is_dir() else [place]
    if not files:
        raise FileNotFoundError(f"{place} holds no file")
    all_ = hashlib.sha256()
    for f in files:
        all_.update((str(f.relative_to(place)) if place.is_dir() else "").encode() + b"\0" + hashlib.sha256(f.read_bytes()).digest())
    return all_.hexdigest()


def conditions() -> str:
    """What the cards were set to: a figure without it cannot be held against another."""
    if not shutil.which("nvidia-smi"):
        return "no nvidia-smi here: write power limit and clocks beside the figures yourself"
    which = ["-i", os.environ["CUDA_VISIBLE_DEVICES"]] if os.environ.get("CUDA_VISIBLE_DEVICES") else []
    r = subprocess.run(["nvidia-smi", *which, "--query-gpu=name,power.limit,clocks.mem", "--format=csv,noheader"], capture_output=True, text=True)
    cards = r.stdout.strip().splitlines()
    return "; ".join(f"{cards.count(c)} x {c}" for c in dict.fromkeys(cards)) if r.returncode == 0 and cards else f"nvidia-smi did not answer: {(r.stderr or r.stdout).strip()[:200]}"


class Turns:
    def __init__(self, a: argparse.Namespace) -> None:
        self.command = {"old": a.old, "new": a.new}
        self.figures, self.same, self.more = re.compile(a.figures), re.compile(a.same) if a.same else None, a.more_is_better
        if not self.figures.groups:
            raise ValueError("--figures needs a group ( ) around the number")
        self.floor = {}
        for f in a.floor:
            name, _, least = f.rpartition("=")
            self.floor[name or "figure"] = float(least)
        self.laps, self.warm = a.laps, a.warm
        self.out = Path(a.out or time.strftime("by-turns-%Y%m%dT%H%M%SZ", time.gmtime()))
        self.got: dict[str, dict[str, list[float]]] = {}
        self.texts: dict[str, list[str]] = {"old": [], "new": []}

    def end(self, code: int, words: str) -> NoReturn:
        last = f"END by_turns, exit {code}: {words}"
        if self.out.is_dir():
            (self.out / "END").write_text(last + "\n")
        print(last, flush=True)
        sys.exit(code)

    def one(self, lap: int, side: str) -> None:
        file = self.out / f"{lap}-{side}.txt"
        with file.open("w") as said:
            r = subprocess.run(["bash", "-c", self.command[side]], stdout=said, stderr=subprocess.STDOUT, env={**os.environ, "LAP": str(lap), "SIDE": side})
        text = file.read_text(errors="replace")
        if r.returncode:
            print("\n".join(text.splitlines()[-12:]))
            self.end(1, f"BROKEN OFF: lap {lap}, {side}: the program ended with {r.returncode}; its words: {file}. Nothing is judged")
        if lap == 0:
            return
        if self.same:
            seen = [m if isinstance(m, str) else " ".join(m) for m in self.same.findall(text)]
            if not seen:
                self.end(3, f"INCONCLUSIVE: lap {lap}, {side} says nothing that --same looks for; its words: {file}")
            self.texts[side].append(" ".join(seen))
        found: dict[str, list[float]] = {}
        for m in self.figures.finditer(text):
            g = m.groupdict()
            found.setdefault((g.get("name") or "figure").strip(), []).append(float(g["value"] if "value" in g else m[1]))
        for name, values in found.items():
            self.got.setdefault(name, {"old": [], "new": []})[side].append(statistics.median(values))
        (self.out / "laps.json").write_text(json.dumps(self.got, indent=1) + "\n")

    def run(self) -> NoReturn:
        self.out.mkdir(parents=True)
        print(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}  {conditions()}\n" + "\n".join(f"{s}: {self.command[s]}" for s in SIDES), flush=True)
        for _ in range(self.warm):
            for side in SIDES:
                self.one(0, side)
        for lap in range(1, self.laps + 1):
            for side in SIDES if lap % 2 else SIDES[::-1]:
                self.one(lap, side)
            print(f"lap {lap} of {self.laps}: " + ", ".join(f"{n} {'/'.join(f'{x[s][-1]:g}' if x[s] else '-' for s in SIDES)}" for n, x in list(self.got.items())[:12]), flush=True)
        if self.same and len(set(self.texts["old"] + self.texts["new"])) > 1:
            self.end(3, f"INCONCLUSIVE: not the same work: old {', '.join(sorted(set(self.texts['old'])))}, new {', '.join(sorted(set(self.texts['new'])))}")
        if not any(x["old"] for x in self.got.values()):
            self.end(3, f"INCONCLUSIVE: no figure in what the old program said ({self.out / '1-old.txt'}): does --figures fit?")
        if unknown := set(self.floor) - set(self.got):
            self.end(3, f"INCONCLUSIVE: --floor names {min(unknown)}, and there is no such figure")
        words: dict[str, str] = {}
        wide = max(map(len, self.got)) + 2
        for name, x in self.got.items():
            if len(x["old"]) == len(x["new"]) == self.laps:
                words[name], text = word(x["old"], x["new"], self.floor.get(name), self.more)
            else:
                words[name], text = "INCONCLUSIVE", f"INCONCLUSIVE: the old one gave it in {len(x['old'])} of {self.laps} laps, the new one in {len(x['new'])} of {self.laps} laps"
            print(f"{name:<{wide}}{text}")
        self.end(3 if "INCONCLUSIVE" in words.values() else 0, "; ".join(f"{sum(w == v for w in words.values())} {v}" for v in dict.fromkeys(words.values())) + f" ({self.laps} laps; {self.out})")


def floats(s: str) -> list[float]:
    got = [float(x) for x in s.split(",") if x.strip()]
    if not all(math.isfinite(x) and x > 0 for x in got):
        raise ValueError(f"{s} holds something that is no time and no speed")
    return got


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    p = argparse.ArgumentParser(description="Old and new by turns. The full text: by_turns.py without arguments.")
    sub = p.add_subparsers(dest="mode", required=True)
    r, j = sub.add_parser("run"), sub.add_parser("judge")
    for q in (r, j):
        q.add_argument("--old", required=True)
        q.add_argument("--new", required=True)
        q.add_argument("--more-is-better", action="store_true")
    r.add_argument("--figures", required=True)
    r.add_argument("--laps", type=int, default=4)
    r.add_argument("--warm", type=int, default=1)
    r.add_argument("--same")
    r.add_argument("--built", nargs=2, type=Path, metavar=("OLD", "NEW"))
    r.add_argument("--floor", action="append", default=[], metavar="NAME=LEAST")
    r.add_argument("--out")
    j.add_argument("--floor", type=float)
    a = p.parse_args(argv)
    if a.more_is_better and a.floor:
        p.error("--floor is a least time; it does not go with --more-is-better")
    try:
        if a.mode == "judge":
            said, text = word(floats(a.old), floats(a.new), None if a.floor is None else floats(str(a.floor))[0], a.more_is_better)
            print(text)
            return 3 if said == "INCONCLUSIVE" else 0
        if a.laps < 3 or a.warm < 0:
            p.error("--laps is 3 or more, --warm 0 or more")
        if a.old == a.new:
            print("REFUSED: old and new are the same command")
            return 3
        if a.built and bytes_of(a.built[0]) == bytes_of(a.built[1]):
            print(f"REFUSED: {a.built[0]} and {a.built[1]} hold the same bytes: the new one was not built, or not where you look (a network drive shows a file late)")
            return 3
        Turns(a).run()
    except (ValueError, OSError, re.error) as e:
        print(f"cannot do that: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
