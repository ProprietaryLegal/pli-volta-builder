#!/usr/bin/env python3
"""server_checks.py against a pretended server that behaves, and against one with each fault it must find."""
import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # Python leaves it out where PYTHONSAFEPATH is set
from stub_server import Stub  # noqa: E402

CHECKS = str(Path(__file__).resolve().parents[1] / "scripts/server_checks.py")


class ServerChecks(unittest.TestCase):
    def run_it(self, *more: str, **faults) -> tuple[int, str]:
        s = Stub(**faults)
        self.addCleanup(s.stop)
        # 40,000 tokens are 0.2 s of reading here: long enough to write beside and to hang up in.
        r = subprocess.run([sys.executable, CHECKS, "--url", s.url, "--long", "40000", "--silent", "5", *more], capture_output=True, text=True, timeout=120)
        return r.returncode, r.stdout + r.stderr

    def test_a_good_server(self) -> None:
        code, text = self.run_it()
        self.assertEqual(code, 0, text)
        self.assertEqual(text.count("PASS"), 8, text)
        self.assertIn("in an answer and in a read", text)

    def test_every_fault_is_found(self) -> None:
        for fault, check in (("whole_is_short", "whole"), ("bad_json", "form"), ("mixes_chats", "callers"), ("dies_when_cancelled", "hang-up"), ("leaks", "hang-up")):
            with self.subTest(fault):
                code, text = self.run_it("--only", check, **{fault: True})
                self.assertEqual(code, 1, text)
                self.assertIn(f"FAIL         {check}", text)

    def test_the_lengths_at_which_it_answers_wrong_are_named(self) -> None:
        code, text = self.run_it("--only", "sizes", wrong_rows=(128, 257))
        self.assertEqual(code, 1, text)
        found = re.search(r"FAIL +sizes: .* at (\d+) to (\d+) tokens", text)
        self.assertIsNotNone(found, text)
        first, last = int(found[1]), int(found[2])
        self.assertTrue(128 <= first <= 133 and 251 <= last <= 256, text)   # every fourth length is asked, met to a token or two
        self.assertIn("1234-NOBODY", text)

    def test_a_model_that_declines_is_quoted(self) -> None:
        code, text = self.run_it("--only", "sizes", declines=True)
        self.assertEqual(code, 1, text)
        self.assertIn("I can't provide that name.", text)

    def test_an_answer_that_was_cut_off_is_no_verdict(self) -> None:
        code, text = self.run_it("--only", "sizes", "--sizes", "100,200", thinks_aloud=True)
        self.assertEqual(code, 3, text)

    def test_lengths_of_ones_own(self) -> None:
        code, text = self.run_it("--only", "sizes", "--sizes", "500,600-620:10", wrong_rows=(128, 257))
        self.assertEqual(code, 0, text)
        self.assertIn("6 lengths", text)   # these four and the two by which it learns how long its words are

    def test_one_caller_is_not_several(self) -> None:
        code, text = self.run_it("--only", "callers", "--callers", "1", mixes_chats=True)
        self.assertEqual(code, 2, text)
        self.assertNotIn("PASS", text)

    def test_two_errors_are_not_the_same_answer(self) -> None:
        code, text = self.run_it(dead=True)
        self.assertEqual(code, 1, text)
        self.assertNotIn("PASS", text)


if __name__ == "__main__":
    unittest.main()
