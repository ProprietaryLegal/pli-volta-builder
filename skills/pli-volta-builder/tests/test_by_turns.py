#!/usr/bin/env python3
"""by_turns.py as it is started: two programs that print their times, run by turns. The times are written here, so every verdict can be worked out by hand."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = str(Path(__file__).resolve().parents[1] / "scripts/by_turns.py")
# A program that notes that it ran and prints the next line of its own list.
PRETEND = """import sys
from pathlib import Path
me = Path(sys.argv[1])
left = me.read_text().splitlines()
Path("order").open("a").write(me.name + " ")
me.write_text("\\n".join(left[1:]))
if left[0] == "break": sys.exit("the card fell off the bus")
print("loading\\n" + left[0].replace("; ", "\\n"))
"""


class ByTurns(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name)
        (self.home / "pretend.py").write_text(PRETEND)

    def says(self, want: int, *argv: str) -> str:
        r = subprocess.run([sys.executable, TOOL, *argv], cwd=self.home, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, want, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def turns(self, want: int, old: list[str], new: list[str], *more: str, figures: str = r"round (?P<name>\w+) (?P<value>[\d.]+) ms") -> str:
        for name, lines in (("old", old), ("new", new)):
            (self.home / name).write_text("\n".join(lines))
        shutil.rmtree(self.home / "out", ignore_errors=True)
        return self.says(want, "run", "--old", f"{sys.executable} pretend.py old", "--new", f"{sys.executable} pretend.py new", "--laps", "3", "--out", "out", "--figures", figures, *more)

    def verdict(self, text: str, name: str) -> str:
        return next(line for line in text.splitlines() if line.startswith(name + " "))

    def test_two_figures_with_a_verdict_each(self) -> None:
        """1x8: old 100.0 100.4 100.2, spread 0.4; the new one is shorter by 0.6, 0.9, 0.5: shown. 4x4: old 50.0 50.3 50.1, spread 0.3; shorter by 0.2,
        0.4, 0.1: not shown. The first run of each is thrown away, however slow it was."""
        text = self.turns(0, ["round 1x8 180 ms; round 4x4 90 ms", "round 1x8 100.0 ms; round 4x4 50.0 ms", "round 1x8 100.4 ms; round 4x4 50.3 ms", "round 1x8 100.2 ms; round 4x4 50.1 ms"],
                          ["round 1x8 170 ms; round 4x4 95 ms", "round 1x8 99.4 ms; round 4x4 49.8 ms", "round 1x8 99.5 ms; round 4x4 49.9 ms", "round 1x8 99.7 ms; round 4x4 50.0 ms"])
        self.assertIn("SHOWN FASTER", self.verdict(text, "1x8"))
        self.assertIn("saves 0.6 (0.60 %)", self.verdict(text, "1x8"))
        self.assertIn("NOT SHOWN", self.verdict(text, "4x4"))
        # to warm up: old new; then by turns, the order changing in every lap, so that a slow drift favours neither
        self.assertEqual((self.home / "order").read_text().split(), "old new old new new old old new".split())
        self.assertEqual(json.loads((self.home / "out/laps.json").read_text())["1x8"], {"old": [100.0, 100.4, 100.2], "new": [99.4, 99.5, 99.7]})
        self.assertEqual(text.splitlines()[-1], (self.home / "out/END").read_text().strip())        # the line that somebody who waits looks for
        self.assertIn("round 1x8 99.5 ms", (self.home / "out/2-new.txt").read_text())
        self.assertIn("File exists: 'out'", self.says(2, "run", "--old", "false", "--new", "true", "--figures", "(x)", "--out", "out"))      # no run writes over another

    def test_more_is_better(self) -> None:
        """Tokens a second: old 100 102 101, spread 2; new more by 3, 4, 3. Then old 103 106 104, spread 3; new less by 4, 5, 4."""
        rate = lambda *v: [f"wrote {x} tokens/s" for x in v]
        text = self.turns(0, rate(90, 100, 102, 101), rate(80, 103, 106, 104), "--more-is-better", figures=r"wrote ([\d.]+) tokens/s")
        self.assertIn("SHOWN FASTER", self.verdict(text, "figure"))
        text = self.turns(0, rate(90, 103, 106, 104), rate(80, 99, 101, 100), "--more-is-better", figures=r"wrote ([\d.]+) tokens/s")
        self.assertIn("SHOWN SLOWER", self.verdict(text, "figure"))

    def test_a_least_time_is_no_limit_for_tokens_a_second(self) -> None:
        """A card that allows 200 tokens a second and gives 111 is at 55 %, not faster than it can be; the floor is a least time, so the two do not go together."""
        said = self.says(2, "judge", "--more-is-better", "--old", "100,101,102", "--new", "110,111,112", "--floor", "200")
        self.assertIn("--floor is a least time", said)
        self.assertNotIn("SHOWN", said)
        self.assertIn("--floor is a least time", self.says(2, "run", "--old", "echo wrote 100", "--new", "echo wrote  110", "--figures", r"wrote +(\d+)", "--more-is-better", "--floor", "figure=200"))
        self.assertFalse(list(self.home.glob("by-turns-*")), "nothing was run")

    def test_what_breaks_off_is_no_figure(self) -> None:
        text = self.turns(1, ["round a 2 ms", "round a 1.0 ms", "round a 1.1 ms", "round a 1.2 ms"], ["round a 2 ms", "round a 0.8 ms", "break", "round a 0.7 ms"])
        self.assertIn("BROKEN OFF: lap 2, new", text)
        self.assertIn("the card fell off the bus", text)
        self.assertNotIn("SHOWN", text)
        self.assertIn("BROKEN OFF", (self.home / "out/END").read_text())

    def test_a_figure_that_is_missing(self) -> None:
        text = self.turns(3, ["round a 2 ms", "round a 1.0 ms", "round a 1.1 ms", "round a 1.2 ms"], ["round a 2 ms", "round a 0.5 ms", "rounds took long", "round a 0.6 ms"])
        self.assertIn("INCONCLUSIVE", self.verdict(text, "a"))
        self.assertIn("2 of 3 laps", self.verdict(text, "a"))
        self.assertIn("no figure in what the old program said", self.turns(3, ["x"] * 4, ["x"] * 4))

    def test_the_answers_must_be_the_same(self) -> None:
        """Faster, and another text: a chat that repeats itself is quick to guess. Nothing is judged on it."""
        say = lambda *v: [f"round a {ms} ms; text {t}" for ms, t in v]
        good = say((2, "f3"), (1.0, "f3"), (1.01, "f3"), (1.02, "f3"))
        self.assertIn("SHOWN FASTER", self.turns(0, good, say((2, "f3"), (0.9, "f3"), (0.9, "f3"), (0.91, "f3")), "--same", r"text (\w+)"))
        text = self.turns(3, good, say((2, "f3"), (0.5, "77"), (0.5, "77"), (0.5, "77")), "--same", r"text (\w+)")
        self.assertIn("INCONCLUSIVE: not the same work: old f3, new 77", text)
        self.assertNotIn("SHOWN", text)
        self.assertIn("nothing that --same looks for", self.turns(3, good, good, "--same", r"answer (\w+)"))

    def test_the_same_build_twice_is_refused(self) -> None:
        for name, words in (("a.so", "one"), ("b.so", "one"), ("c.so", "two")):
            (self.home / name).write_text(words)
        lines = ["round a 1.0 ms", "round a 1.1 ms", "round a 1.2 ms", "round a 1.3 ms"]
        self.assertIn("REFUSED: a.so and b.so hold the same bytes", self.turns(3, lines, lines, "--built", "a.so", "b.so"))
        self.assertFalse((self.home / "order").exists())
        self.assertIn("NOT SHOWN", self.turns(0, lines, lines, "--built", "a.so", "c.so"))
        for name in ("d", "e"):
            (self.home / name / "sub").mkdir(parents=True)
            (self.home / name / "sub/k.so").write_text("the same kernel")
        self.assertIn("REFUSED: d and e hold the same bytes", self.turns(3, lines, lines, "--built", "d", "e"))
        self.assertIn("REFUSED: old and new are the same command", self.says(3, "run", "--old", "true", "--new", "true", "--figures", "x", "--out", "o2"))

    def test_figures_that_are_there_already(self) -> None:
        self.assertIn("SHOWN FASTER: median 100.2 -> 99.5, saves 0.6 (0.60 %)", self.says(0, "judge", "--old", "100.0,100.4,100.2", "--new", "99.4,99.5,99.7"))
        # the same, but the last lap saves 0.3 only: less than the spread, although it is shorter in 3 of 3
        self.assertIn("shorter in 3 of 3 laps", self.says(0, "judge", "--old", "100.0,100.4,100.2", "--new", "99.4,99.5,99.9"))
        self.assertIn("least -0.6", self.says(0, "judge", "--old", "100.0,100.4,100.2", "--new", "100.6,101.0,100.7"))
        self.assertIn("three or more laps", self.says(3, "judge", "--old", "100,101", "--new", "99,99"))
        self.assertIn("rounded too far", self.says(3, "judge", "--old", "100,100,100", "--new", "99,99,99"))
        # 4.69 MB read at 868 GB/s take 5.4 us. A kernel of 5.61 is at 5.4 / 5.61 = 96 % of that; one of 4.0 cannot have read it all; of five
        # launches two failed at once: the middle one is good, the two are not, in the new form or in the old one
        self.assertIn("96 % of what the card allows (5.4)", self.says(0, "judge", "--old", "6.0,6.1,6.05", "--new", "5.6,5.62,5.61", "--floor", "5.4"))
        for old, new, lap in (("6.0,6.1,6.05", "4.0,4.01,4.02", "4"), ("6.0,6.1,6.05,6.02,6.08", "5.6,0.01,5.62,0.01,5.61", "0.01"), ("0.02,0.03,0.025", "5.6,5.62,5.61", "0.02")):
            self.assertIn(f"a lap of {lap} is faster than the card can be", self.says(3, "judge", "--old", old, "--new", new, "--floor", "5.4"))
        self.says(2, "judge", "--old", "100,nan,101", "--new", "99,99,99")
        self.says(2, "judge", "--old", "0,1,1", "--new", "1,1,1")


if __name__ == "__main__":
    unittest.main()
