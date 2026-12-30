#!/usr/bin/env python3
"""bench.py: its arithmetic with times given by hand, then the whole of it against a pretended server whose speeds are known."""
import argparse
import json
import re
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))   # Python leaves it out where PYTHONSAFEPATH is set
from stub_server import Stub  # noqa: E402

BENCH = str(Path(__file__).resolve().parents[1] / "scripts/bench.py")
sys.path.insert(0, str(Path(BENCH).parent))
import bench  # noqa: E402
import chat  # noqa: E402
SHORT = ["--reads", "20000,60000", "--turns", "2000", "--turn-context", "20000", "--contexts", "1000", "--kinds", "prose", "--chats", "1,2", "--chat-context", "2000", "--answer", "60", "--smi", ""]


class Told:
    """A server whose answers carry times that somebody wrote down."""

    def __init__(self, *answers: tuple[float, float, int, int, int | None], rounds: tuple[int, ...] = ()) -> None:
        self.answers, self.rounds = [chat.Answer("", "length", first, end, 0.0, prompt, words, cached) for first, end, prompt, words, cached in answers], list(rounds)

    def ask(self, *a, **more) -> chat.Answer:
        return self.answers.pop(0)

    def counter(self, name: str) -> float:
        return self.rounds.pop(0)


class Arithmetic(unittest.TestCase):
    """No clock in it, so a busy machine changes nothing. first word after, last word after, tokens of the prompt, of the answer, from the cache."""

    def bench(self, *answers: tuple[float, float, int, int, int | None], rounds: tuple[int, ...] = (), tells: bool = True) -> bench.Bench:
        b = bench.Bench.__new__(bench.Bench)
        b.tells = tells
        b.a = argparse.Namespace(turn_context=20_000, chat_context=2_000, answer=61, rounds_metric="rounds")
        b.text, b.server = SimpleNamespace(piece=lambda tokens: ""), Told(*answers, rounds=rounds)
        return b

    def test_reading(self) -> None:
        self.assertEqual(self.bench((0.25, 0.5, 50_000, 8, 0)).read(50_000), {"tokens": 50_000, "first_s": 0.25, "read_per_s": 200_000})

    def test_a_turn(self) -> None:
        self.assertEqual(self.bench((0.1, 0.2, 20_000, 64, 0), (0.02, 0.1, 22_100, 32, 20_000)).turn(2_000), {"tokens": 2_100, "chat_tokens": 22_100, "first_s": 0.02})

    def test_a_turn_whose_chat_was_thrown_out(self) -> None:   # a server that tells what it had says nothing when it had nothing
        answers = (0.1, 0.2, 20_000, 64, None), (11.0, 11.1, 22_100, 32, None)
        with self.assertRaisesRegex(chat.ServerError, "read again: 22100 tokens"):
            self.bench(*answers).turn(2_000)
        self.assertEqual(self.bench(*answers, tells=False).turn(2_000)["first_s"], 11.0)   # one that never tells: SUMMARY.md says so

    def test_writing(self) -> None:   # 60 tokens after the first in half a second; 25 rounds
        got = self.bench((0.5, 1.0, 1_000, 61, 0), rounds=(100, 125)).write("prose", 1_000, 0)
        self.assertEqual((got["write_per_s"], got["ms_a_round"], got["kept_a_round"]), (120, 20, 2.44))

    def test_two_chats_at_once(self) -> None:   # two that are only read beforehand; then 60 tokens in half a second, and in a whole one
        got = self.bench((0.1, 0.1, 2_000, 1, 0), (0.1, 0.1, 2_000, 1, 0), (0.5, 1.0, 2_000, 61, 2_000), (0.75, 1.75, 2_000, 61, 2_000)).together(2)
        self.assertEqual(got, {"write_per_s": 180, "slowest_per_s": 60, "fastest_per_s": 120, "first_s": 0.75})


class Bench(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.out = Path(t.name)

    def run_it(self, server: Stub, *more: str) -> subprocess.CompletedProcess[str]:
        self.addCleanup(server.stop)
        return subprocess.run([sys.executable, BENCH, "run", "--url", server.url, "--out", str(self.out / "b"), *SHORT, *more], capture_output=True, text=True, timeout=120)

    def test_a_server_that_does_not_answer_is_no_failed_figure(self) -> None:
        """Nothing listens there: it is still loading, or it ended. A free port of this machine, as the system gives it."""
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            url = f"http://127.0.0.1:{s.getsockname()[1]}"
        for more in ([], ["--model", "m"]):                 # with a name for the model the first question comes later
            r = subprocess.run([sys.executable, BENCH, "run", "--url", url, "--out", str(self.out / "b"), *SHORT, *more], capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
            self.assertRegex(r.stdout, rf"INCONCLUSIVE: no server answers at {url}")
            self.assertNotIn("Traceback", r.stderr)

    def results(self) -> dict[str, float]:
        return json.loads((self.out / "b/results.json").read_text())

    def test_the_figures_are_right(self) -> None:
        server = Stub(piece_s=0.02)
        r = self.run_it(server)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        got = self.results()
        # The server knows the right times by its own clock. The bench may see a little more: the connection, and how late this machine
        # wakes a program. On a quiet machine that is 60 ms at most, on a full one several times what the server itself was kept waiting.
        slack, blur = 0.06 + 4 * server.late, 0.01 + 4 * server.late
        if server.late > 0.01:
            print(f"this machine woke the server up to {server.late * 1000:.0f} ms late: the limits are wide")

        def by_the_server(what: str, new: int, cached: int = 0) -> tuple[float, float]:
            near = [n[what] for n in server.notes if n["words"] > 1 and abs(n["tokens"] - n["cached"] - new) <= max(10, new / 5) and abs(n["cached"] - cached) <= max(10, cached / 5)]
            self.assertTrue(near, f"no answer after {new} new tokens beside {cached}: {server.notes}")
            return min(near), max(near)

        # 60,000 tokens at 200,000 a second: 0.3 s.
        low, high = by_the_server("first", 60_000)
        self.assertGreaterEqual(low, 0.27)
        self.assertTrue(low <= got["read_60000_first_s"] <= high + slack, (low, high, slack, got))
        self.assertAlmostEqual(got["read_60000_read_per_s"] * got["read_60000_first_s"], 60_000, delta=7_000)
        # 2,000 new tokens: 0.01 s; the 20,000 of the chat are in the cache.
        low, high = by_the_server("first", 2_000, 20_000)
        self.assertTrue(low <= got["turn_2000_first_s"] <= high + slack, (low, high, slack, got))
        # 60 tokens: 59 after the first, 29 pauses of 20 ms: at most 102 a second. Two tokens a round.
        low, high = by_the_server("writing", 1_000)
        self.assertGreaterEqual(low, 0.58)
        self.assertTrue(59 / (high + blur) <= got["write_prose_1000_0_write_per_s"] <= 59 / max(low - blur, 0.001), (low, high, blur, got))
        self.assertAlmostEqual(got["write_prose_1000_0_kept_a_round"], 2, delta=0.01)
        # Two chats at once write twice as much in sum.
        low, high = by_the_server("writing", 0, 2_000)
        for chats in (1, 2):
            self.assertTrue(chats * 59 / (high + blur) <= got[f"together_{chats}_write_per_s"] <= chats * 59 / max(low - blur, 0.001), (chats, low, high, blur, got))
        # What a page has to say beside the figures: when, on what, how long the chats were.
        self.assertEqual({k: got.get(k) for k in ("turn_context", "chat_context", "answer_tokens", "passes", "bench_words")}, {"turn_context": 20_000, "chat_context": 2_000, "answer_tokens": 60, "passes": 2, "bench_words": ""})
        self.assertRegex(str(got.get("bench_date")), r"^20\d\d-\d\d-\d\d$")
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

    def test_what_was_missing_is_read_cold_too(self) -> None:
        """The same command again, against a server that still holds what it has read: with and without its word on that."""
        for silent in (False, True):
            with self.subTest(silent=silent):
                s = Stub(silent_cache=silent)
                r = self.run_it(s, "--passes", "1", "--out", str(self.out / f"{silent}"))
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                (self.out / f"{silent}/groups/read-60000.1.json").unlink()
                r = self.run_it(s, "--passes", "1", "--out", str(self.out / f"{silent}"))
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn("1 figures to measure", r.stdout)
                got = json.loads((self.out / f"{silent}/results.json").read_text())["read_60000_read_per_s"]
                self.assertLess(got, 210_000, "the server reads 200,000 a second: more than that came from its cache")
                self.assertEqual("does not say how many tokens" in (self.out / f"{silent}/SUMMARY.md").read_text(), silent)

    def test_a_bench_without_a_figure_says_so(self) -> None:
        r = self.run_it(Stub(), "--reads", "", "--turns", "", "--contexts", "", "--chats", "")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        for folder in ("b", "never"):
            r = subprocess.run([sys.executable, BENCH, "summary", str(self.out / folder)], capture_output=True, text=True, timeout=60)
            self.assertEqual((r.returncode, "NO FIGURE" in r.stdout), (3, True), r.stdout + r.stderr)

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
