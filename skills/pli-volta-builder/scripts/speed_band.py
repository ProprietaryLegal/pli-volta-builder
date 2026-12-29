#!/usr/bin/env python3
"""speed_band.py : is a speed difference shown, or is it noise? Four ways to measure, one judge for each.

  speed_band.py laps   --old 353.1,352.8,353.4,353.0 --new 349.2,349.5,349.1,349.3 [--floor 214]
      One card, one process: old and new form in turn, lap after lap (old new | new old | old new ...), times of the same work.
        SHOWN FASTER   in every lap the new form is shorter by more than the spread (longest minus shortest) of the old form
        SHOWN SLOWER   the same the other way round
        NOT SHOWN      anything else. It is no gain until it is shown; it is no loss either
      This is the judge for a kernel or a layer. It has no percentage: 0.3 % that shows itself in every lap goes in.
      --floor is the least time this card allows for the work (references/kernel-building.md, "What the card allows"). The answer then says how
      near the new form is; one lap more than 10 % below it, old or new, makes it INCONCLUSIVE: work was left out, the data was warm, or a
      launch had failed.

  speed_band.py blocks --order off,on,on,off,off,on,on,off --metric round_ms=19.6,19.3,... --metric turn_ms=...
      One running server: a setting switched off and on in blocks, the same requests in each. Neighbouring blocks are pairs.
        ON             some metric is shorter with it in every pair, and no other is longer in more than half of them
        OFF            some metric is longer with it in every pair
        INCONCLUSIVE   anything else: it stays out

  speed_band.py band   --ref 25.10,25.30 --arm 24.60,24.70 [--lower-is-better] [--cutoff-pct 0]
      Whole launches: REF are two or more launches (or passes) of the unchanged build in the same session at the same power.
        FASTER / SLOWER  the medians differ by more than the reference runs differ among themselves
        WITHIN BAND      they do not. Launches wobble by about a percent: a smaller gain needs `laps`, not more launches

  speed_band.py abba   --pairs A1,B1,B2,A2[,A3,B3,B4,A4...] [--lower-is-better] [--cutoff-pct 0]
      The order cancels a slow drift. FASTER / SLOWER when every neighbouring pair (A1 B1, A2 B2, ...) points the same way,
      else NOT SHOWN.

--cutoff-pct is for an owner who wants a floor under what is adopted, in percent of the reference. There is none by default: an exact
change that is shown to be faster goes in however small, because many small ones add up and none of them costs anything.
Give milliseconds a decode round, not tokens a second: the latter also moves with the drafter's luck on the text.
Exit: 0 decided (also NOT SHOWN and WITHIN BAND), 3 INCONCLUSIVE, 2 usage. CPU only.
"""
from __future__ import annotations

import argparse
import math
import statistics
import sys

Verdict = tuple[str, str]


def laps(old: list[float], new: list[float], floor: float | None = None) -> Verdict:
    if len(old) != len(new) or len(old) < 3:
        return "INCONCLUSIVE", f"give three or more laps, each with an old and a new time (got {len(old)} and {len(new)})"
    spread = max(old) - min(old)
    if spread == 0:
        return "INCONCLUSIVE", "every old lap has the very same time: the figures are rounded too far to show anything"
    if floor and min(old + new) < 0.9 * floor:
        return "INCONCLUSIVE", f"a lap of {min(old + new):g} is faster than the card can be ({floor:g}): look for work that was left out, data that was warm, a launch that failed"
    saved = [o - n for o, n in zip(old, new)]
    word = "SHOWN FASTER" if min(saved) > spread else "SHOWN SLOWER" if max(saved) < -spread else "NOT SHOWN"
    middle = statistics.median(saved)
    text = (f"{word}: median {statistics.median(old):g} -> {statistics.median(new):g}, saves {middle:.4g} "
            f"({100 * middle / statistics.median(old):.2f} %) a lap; least {min(saved):.4g}, most {max(saved):.4g}; spread of the old form {spread:.4g}" + (f"; the new form is at {100 * floor / statistics.median(new):.0f} % of what the card allows ({floor:g})" if floor else ""))
    if word == "NOT SHOWN" and middle > 0:
        text += (f"; shorter in {sum(x > 0 for x in saved)} of {len(saved)} laps. More replays inside a lap make the spread smaller; so does a whole layer "
                 "in place of one kernel. Do not repeat the same laps until they pass")
    return word, text


def blocks(order: list[str], metrics: dict[str, list[float]]) -> Verdict:
    pairs = [(i, i + 1) for i in range(0, len(order) - 1, 2)]
    if len(order) % 2 or len(pairs) < 3 or any({order[a], order[b]} != {"off", "on"} for a, b in pairs):
        return "INCONCLUSIVE", "give six or more blocks as neighbouring pairs of off and on"
    if not metrics or any(len(v) != len(order) for v in metrics.values()):
        return "INCONCLUSIVE", "give every metric one value a block"
    saved = {m: [v[a if order[a] == "off" else b] - v[a if order[a] == "on" else b] for a, b in pairs] for m, v in metrics.items()}
    shorter = {m: sum(x > 0 for x in s) for m, s in saved.items()}
    longer = {m: sum(x < 0 for x in s) for m, s in saved.items()}
    n = len(pairs)
    lost, won = [m for m in saved if longer[m] == n], [m for m in saved if shorter[m] == n]
    word = "OFF" if lost else "ON" if won and all(longer[m] * 2 <= n for m in saved) else "INCONCLUSIVE"
    each = "; ".join(f"{m}: shorter with it in {shorter[m]} of {n} pairs, median saving {statistics.median(s):.4g}" for m, s in saved.items())
    return word, f"{word}: {each}"


def band(ref: list[float], arm: list[float], lower_is_better: bool, cutoff_pct: float = 0) -> Verdict:
    if len(ref) < 2 or not arm:
        return "INCONCLUSIVE", f"needs two or more reference runs and an arm run (got {len(ref)}, {len(arm)})"
    spread, r, a = max(ref) - min(ref), statistics.median(ref), statistics.median(arm)
    cutoff = abs(r) * cutoff_pct / 100
    width = max(spread, cutoff)
    if width == 0:
        return "INCONCLUSIVE", "the reference runs have the very same figure: rounded too far, or one run given twice"
    d = a - r
    word = "WITHIN BAND" if abs(d) <= width else "FASTER" if (d < 0) == lower_is_better else "SLOWER"
    source = "what the reference runs differ among themselves" if spread >= cutoff else f"the owner's floor of {cutoff_pct:g} %"
    return word, f"{word}: arm median {a:g}, reference median {r:g}, difference {d:+.4g} ({100 * d / r:+.2f} %); band {width:.4g} = {source}"


def abba(values: list[float], lower_is_better: bool, cutoff_pct: float = 0) -> Verdict:
    if len(values) < 4 or len(values) % 4:
        return "INCONCLUSIVE", "needs blocks of four values: A, B, B, A"
    a = [values[i + k] for i in range(0, len(values), 4) for k in (0, 3)]
    b = [values[i + k] for i in range(0, len(values), 4) for k in (1, 2)]
    diffs = [y - x for x, y in zip(a, b)]
    mean, cutoff = statistics.mean(diffs), abs(statistics.mean(a)) * cutoff_pct / 100
    agree = all(x < 0 for x in diffs) or all(x > 0 for x in diffs)
    word = "NOT SHOWN" if not agree or abs(mean) <= cutoff else "FASTER" if (mean < 0) == lower_is_better else "SLOWER"
    floor = f"; the owner's floor is {cutoff:.4g}" if cutoff else ""
    return word, f"{word}: B minus A in each pair {', '.join(f'{x:+.4g}' for x in diffs)}; mean {mean:+.4g} ({100 * mean / statistics.mean(a):+.2f} %){floor}"


def self_test() -> int:
    bad = 0
    eight = ["off", "on", "on", "off", "off", "on", "on", "off"]
    cases: list[tuple[Verdict, str, str]] = [
        # Old 100.0 100.4 100.2: spread 0.4. New is shorter by 0.6, 0.9, 0.5: each more than 0.4. Median saving 0.6.
        (laps([100.0, 100.4, 100.2], [99.4, 99.5, 99.7]), "SHOWN FASTER", "saves 0.6 (0.60 %)"),
        # The same, but the last lap saves 0.3 only: under the spread, although it is shorter in 3 of 3.
        (laps([100.0, 100.4, 100.2], [99.4, 99.5, 99.9]), "NOT SHOWN", "shorter in 3 of 3 laps"),
        (laps([100.0, 100.4, 100.2], [100.6, 101.0, 100.7]), "SHOWN SLOWER", "least -0.6"),
        (laps([100.0, 100.4], [99.0, 99.0]), "INCONCLUSIVE", "three or more laps"),
        (laps([100, 100, 100], [99, 99, 99]), "INCONCLUSIVE", "rounded too far"),
        # 4.69 MB read at 868 GB/s take 5.4 us. A kernel of 5.61 is at 5.4 / 5.61 = 96 % of that; one of 4.0 cannot have read it all.
        (laps([6.0, 6.1, 6.05], [5.6, 5.62, 5.61], 5.4), "SHOWN FASTER", "96 % of what the card allows (5.4)"),
        (laps([6.0, 6.1, 6.05], [4.0, 4.01, 4.02], 5.4), "INCONCLUSIVE", "faster than the card can be"),
        # Two launches of five failed at once: the middle time is good, the two are not. The same for the old form: it would make every new one slower.
        (laps([6.0, 6.1, 6.05, 6.02, 6.08], [5.6, 0.01, 5.62, 0.01, 5.61], 5.4), "INCONCLUSIVE", "a lap of 0.01 is faster than the card can be"),
        (laps([0.02, 0.03, 0.025], [5.6, 5.62, 5.61], 5.4), "INCONCLUSIVE", "a lap of 0.02 is faster than the card can be"),
        # Pairs (off on)(on off)(off on)(on off). Round: 20.0-19.7, 20.1-19.8, 20.0-19.9, 20.2-19.9: shorter in 4 of 4, median 0.3.
        # Turn: 500-501, 502-500, 500-499, 501-503: longer in 2 of 4, which is not more than half.
        (blocks(eight, {"round": [20.0, 19.7, 19.8, 20.1, 20.0, 19.9, 19.9, 20.2], "turn": [500, 501, 500, 502, 500, 499, 503, 501]}), "ON", "round: shorter with it in 4 of 4 pairs, median saving 0.3"),
        # Turn is now longer with it in 3 of 4: more than half.
        (blocks(eight, {"round": [20.0, 19.7, 19.8, 20.1, 20.0, 19.9, 19.9, 20.2], "turn": [500, 501, 503, 502, 500, 499, 503, 501]}), "INCONCLUSIVE", "turn: shorter with it in 1 of 4"),
        (blocks(eight, {"round": [20.0, 20.7, 20.8, 20.1, 20.0, 20.9, 20.9, 20.2]}), "OFF", "0 of 4"),
        (blocks(["off", "off", "on", "on", "off", "on"], {"round": [1, 2, 3, 4, 5, 6]}), "INCONCLUSIVE", "neighbouring pairs"),
        # Reference 25.1 25.3: spread 0.2, median 25.2. Arm 24.65: 0.55 less. Arm 25.05: 0.15 less, inside 0.2.
        (band([25.1, 25.3], [24.6, 24.7], True), "FASTER", "difference -0.55"),
        (band([25.1, 25.3], [25.05], True), "WITHIN BAND", "band 0.2 = what the reference runs differ"),
        # Tokens a second, more is better: 97 against 101 with a spread of 2.
        (band([100, 102], [97], False), "SLOWER", "difference -4"),
        # An owner's floor of 3 % of 100.25 is 3.0075: a gain of 2.25 is not enough there, and is without the floor.
        (band([100, 100.5], [102.5], False, 3), "WITHIN BAND", "band 3.007"),
        (band([100, 100.5], [102.5], False), "FASTER", "band 0.5"),
        (band([100], [97], False), "INCONCLUSIVE", "two or more reference runs"),
        (band([100, 100], [97], False), "INCONCLUSIVE", "very same figure"),
        # A1 30, B1 29.6, B2 29.7, A2 30.1: pairs -0.4 and -0.4; mean -0.4; a floor of 1.8 % of 30.05 is 0.5409.
        (abba([30, 29.6, 29.7, 30.1], True), "FASTER", "mean -0.4 (-1.33 %)"),
        (abba([30, 29.6, 29.7, 30.1], True, 1.8), "NOT SHOWN", "floor is 0.5409"),
        # The second pair points the other way.
        (abba([30, 29.6, 30.2, 30.1], True), "NOT SHOWN", "-0.4, +0.1"),
        (abba([30, 29.6, 29.7], True), "INCONCLUSIVE", "blocks of four"),
    ]
    for (word, text), want, part in cases:
        good = word == want and part in text
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} {text}")
    # A run that broke off and wrote nan or 0 is no figure: it is under no band, and neither faster nor slower.
    for words, argv in (("an arm that is no number", ["band", "--ref", "100,102", "--arm", "nan"]), ("figures of nothing", ["abba", "--pairs", "0,1,1,0"])):
        got = main(argv)
        bad += got != 2
        print(f"{'ok  ' if got == 2 else 'FAIL'} {words}: exit {got}, want 2")
    print("speed_band self-test:", "PASS" if not bad else f"{bad} FAILED")
    return 1 if bad else 0


def floats(s: str) -> list[float]:
    got = [float(x) for x in s.split(",") if x.strip()]
    if not all(math.isfinite(x) and x > 0 for x in got):
        raise ValueError(f"{s} holds something that is no time and no speed")
    return got


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        return self_test()
    if not argv:
        print(__doc__)
        return 2
    p = argparse.ArgumentParser(description="Is a speed difference shown, or is it noise? The full text: head of this file.")
    sub = p.add_subparsers(dest="mode", required=True)
    q = sub.add_parser("laps")
    q.add_argument("--old", required=True)
    q.add_argument("--new", required=True)
    q.add_argument("--floor", type=float, help="the least time the card allows, in the same unit")
    q = sub.add_parser("blocks")
    q.add_argument("--order", required=True)
    q.add_argument("--metric", action="append", required=True, metavar="NAME=V,V,...")
    for name, first in (("band", "--ref"), ("abba", "--pairs")):
        q = sub.add_parser(name)
        q.add_argument(first, required=True)
        if name == "band":
            q.add_argument("--arm", required=True)
        q.add_argument("--lower-is-better", action="store_true")
        q.add_argument("--cutoff-pct", type=float, default=0, help="the owner's floor, percent of the reference; default none")
    a = p.parse_args(argv)
    try:
        if a.mode == "laps":
            word, text = laps(floats(a.old), floats(a.new), None if a.floor is None else floats(str(a.floor))[0])
        elif a.mode == "blocks":
            word, text = blocks(a.order.split(","), {m.split("=", 1)[0]: floats(m.split("=", 1)[1]) for m in a.metric})
        elif a.mode == "band":
            word, text = band(floats(a.ref), floats(a.arm), a.lower_is_better, a.cutoff_pct)
        else:
            word, text = abba(floats(a.pairs), a.lower_is_better, a.cutoff_pct)
    except (ValueError, IndexError) as e:
        print(f"cannot read the figures: {e}", file=sys.stderr)
        return 2
    print(text if text.startswith(word) else f"{word}: {text}")
    return 3 if word == "INCONCLUSIVE" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
