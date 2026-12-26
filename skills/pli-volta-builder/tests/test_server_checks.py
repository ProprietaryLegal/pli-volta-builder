#!/usr/bin/env python3
"""server_checks.py against a pretended server that behaves, and against one with each fault it must find."""
import subprocess
import sys
import unittest
from pathlib import Path

from stub_server import Stub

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
        self.assertEqual(text.count("PASS"), 7, text)
        self.assertIn("in an answer and in a read", text)

    def test_every_fault_is_found(self) -> None:
        for fault, check in (("whole_is_short", "whole"), ("bad_json", "form"), ("mixes_chats", "callers"), ("dies_when_cancelled", "hang-up"), ("leaks", "hang-up")):
            with self.subTest(fault):
                code, text = self.run_it("--only", check, **{fault: True})
                self.assertEqual(code, 1, text)
                self.assertIn(f"FAIL         {check}", text)

    def test_two_errors_are_not_the_same_answer(self) -> None:
        code, text = self.run_it(dead=True)
        self.assertEqual(code, 1, text)
        self.assertNotIn("PASS", text)


if __name__ == "__main__":
    unittest.main()
