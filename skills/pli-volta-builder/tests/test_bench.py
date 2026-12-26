#!/usr/bin/env python3
"""bench.py against a pretended server whose speeds are known: it reads 200,000 tokens a second and writes two tokens every 4 ms."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from stub_server import Stub

BENCH = str(Path(__file__).resolve().parents[1] / "scripts/bench.py")
SHORT = ["--reads", "20000,60000", "--turns", "2000", "--turn-context", "20000", "--contexts", "1000", "--kinds", "prose", "--chats", "1,2", "--chat-context", "2000", "--answer", "60", "--smi", ""]


class Bench(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.out = Path(t.name)

    def run_it(self, server: Stub, *more: str) -> subprocess.CompletedProcess[str]:
        self.addCleanup(server.stop)
        return subprocess.run([sys.executable, BENCH, "run", "--url", server.url, "--out", str(self.out / "b"), *SHORT, *more], capture_output=True, text=True, timeout=120)

    def results(self) -> dict[str, float]:
        return json.loads((self.out / "b/results.json").read_text())

    def test_the_figures_are_right(self) -> None:
        r = self.run_it(Stub())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        got = self.results()
        # 60,000 tokens at 200,000 a second: 0.3 s and a little for the connection.
        self.assertAlmostEqual(got["read_60000_first_s"], 0.3, delta=0.06)
        self.assertAlmostEqual(got["read_60000_read_per_s"], 200_000, delta=40_000)
        # 2,000 new tokens: 0.01 s; the 20,000 of the chat are in the cache.
        self.assertLess(got["turn_2000_first_s"], 0.06)
        # 60 tokens: 59 after the first, 29 pauses of 4 ms or a little more: at most 508 a second. Two tokens a round.
        self.assertTrue(330 < got["write_prose_1000_0_write_per_s"] <= 510, got)
        self.assertAlmostEqual(got["write_prose_1000_0_kept_a_round"], 2, delta=0.01)
        self.assertAlmostEqual(got["together_2_write_per_s"] / got["together_1_write_per_s"], 2, delta=0.5)
        text = (self.out / "b/SUMMARY.md").read_text()
        self.assertIn("NOBODY KEPT THE MACHINE QUIET", text)
        self.assertIn("| prose | 1,0", text)
        self.assertNotIn("w1", json.dumps([json.loads(p.read_text()) for p in (self.out / "b/groups").iterdir()]), "no text of an answer is kept")

    def test_it_goes_on_where_it_stopped(self) -> None:
        s = Stub()
        self.run_it(s, "--passes", "1")
        kept = {p.name: p.read_text() for p in (self.out / "b/groups").iterdir()}
        r = self.run_it(s, "--passes", "1")
        self.assertIn("0 figures to measure", r.stdout)
        self.assertEqual(kept, {p.name: p.read_text() for p in (self.out / "b/groups").iterdir()})

    def test_a_read_from_the_cache_is_no_cold_read(self) -> None:
        r = self.run_it(Stub(always_cached=True), "--passes", "1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("not a cold read", r.stdout)
        self.assertNotIn("read_60000_read_per_s", self.results())

    def test_the_templates_name_figures_that_exist(self) -> None:
        self.addCleanup((s := Stub()).stop)
        r = subprocess.run([sys.executable, BENCH, "run", "--url", s.url, "--out", str(self.out / "b"), "--passes", "1", "--answer", "20", "--smi", ""], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        measured = self.results()
        marks = {m for f in Path(BENCH).parents[1].glob("templates/*.template.md") for m in re.findall(r"\{\{((?:read|turn|write|together)_[^:}]*)", f.read_text())}
        self.assertGreater(len(marks), 5)
        self.assertEqual(sorted(marks - set(measured)), [], "a page asks for a figure that a bench with the usual lengths does not measure")

    def test_it_waits_for_a_quiet_machine(self) -> None:
        r = self.run_it(Stub(), "--quiet-file", str(self.out / "QUIET"))
        self.assertEqual((r.returncode, (self.out / "b/results.json").exists()), (75, False), r.stdout)
        (self.out / "QUIET").write_text("the bench")
        r = self.run_it(Stub(), "--quiet-file", str(self.out / "QUIET"), "--passes", "1")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("kept quiet", (self.out / "b/SUMMARY.md").read_text())


if __name__ == "__main__":
    unittest.main()
