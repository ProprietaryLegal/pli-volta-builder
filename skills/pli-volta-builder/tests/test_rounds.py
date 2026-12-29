#!/usr/bin/env python3
"""rounds.py with a stand-in for the agent: a program that reads its order, works or does not, and ends. No agent, no card, no net."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROUNDS = str(Path(__file__).resolve().parents[1] / "scripts/rounds.py")
# The agent keeps nothing in its head: all it knows is what it is told and what lies on the disk. The word behind it is its mood today.
AGENT = r'''
import os, subprocess, sys, time
from pathlib import Path
order, page, mood = sys.stdin.read(), Path("PROGRESS.md"), sys.argv[1]
said = page.read_text()
Path("told").open("a").write(order + "\n======\n")
Path("where").write_text(os.getcwd())
steps = said.count("step done")
if mood == "falls":
    sys.exit("no answer from the model")
if mood == "idle":
    sys.exit()
if mood == "stands" and steps == 1:
    Path("standing").write_text(str(os.getpid()))
    time.sleep(120)
if mood == "leaves":
    Path("standing").write_text(str(subprocess.Popen(["sleep", "120"]).pid))
page.write_text(said + f"step done: {steps + 1}\n")
print(f"I did step {steps + 1}")
if mood == "shut out":
    Path("WAITS").write_text("the owner's word: the door is closed since a card error\nand more words\n")
if mood == "works" and steps + 1 == 3:
    Path("STOP").write_text("at 96 % of what the card allows\nand more words\n")
'''


class Rounds(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.place = Path(t.name).resolve() / "gate"
        self.place.mkdir()
        (self.place / "BRIEF.md").write_text("Make the gate faster.\n")
        (self.place / "PROGRESS.md").write_text("begun\n")
        (self.place / "agent.py").write_text(AGENT)

    def run_it(self, mood: str, want: int, *words: str, options: tuple[str, ...] = ("--hours", "0.1")) -> str:
        r = subprocess.run([sys.executable, ROUNDS, str(self.place), *options, "--", sys.executable, str(self.place / "agent.py"), mood], capture_output=True, text=True, timeout=90)
        self.assertEqual(r.returncode, want, r.stdout + r.stderr)
        for w in words:
            self.assertIn(w, r.stdout)
        return r.stdout

    def told(self) -> list[str]:
        return (self.place / "told").read_text().split("\n======\n")[:-1]

    def test_it_begins_a_fresh_session_until_one_says_that_it_is_done(self) -> None:
        out = self.run_it("works", 0)
        self.assertEqual(out.splitlines()[-1], "FINISHED after 3 rounds: at 96 % of what the card allows")
        self.assertEqual(len(self.told()), 3)
        for word in ("BRIEF.md", "PROGRESS.md", "Now", "STOP"):
            self.assertIn(word, self.told()[0])
        self.assertIn("I did step 2", (self.place / "rounds/002/said.txt").read_text())
        self.run_it("works", 0, "FINISHED already", "take STOP away")          # and it does not begin again by itself
        self.assertEqual(len(self.told()), 3)

    def test_the_rounds_that_were_allowed_are_used_up_and_it_can_go_on(self) -> None:
        out = self.run_it("works", 75, "NOT FINISHED", options=("--hours", "0.1", "--rounds", "2"))
        self.assertIn("2 rounds", out)
        self.run_it("works", 0, "FINISHED after 1 round")
        self.assertTrue((self.place / "rounds/003/said.txt").exists())          # it counts on
        self.assertEqual(len((self.place / "rounds/LEDGER.tsv").read_text().splitlines()), 3)

    def test_a_round_that_leaves_nothing_behind_ends_it(self) -> None:
        self.run_it("idle", 1, "wrote nothing into PROGRESS.md", "rounds/001/said.txt")
        self.assertEqual(len(self.told()), 1)

    def test_one_that_can_only_wait_is_not_asked_all_night(self) -> None:
        out = self.run_it("shut out", 75)
        self.assertEqual(out.splitlines()[-1], "NOT FINISHED after 1 round: it waits for the owner's word: the door is closed since a card error. When that is there, the same command goes on")
        self.assertEqual(len(self.told()), 1)
        self.assertIn("WAITS", self.told()[0])
        self.run_it("works", 0, "it waited for the owner's word", "FINISHED after 2 rounds")     # who starts it again says that it is there
        self.assertFalse((self.place / "WAITS").exists())

    def test_an_agent_that_fails_is_not_asked_again(self) -> None:
        self.run_it("falls", 1, "ended with code 1", "rounds/001/said.txt")
        self.assertEqual(len(self.told()), 1)

    def test_when_the_time_is_over_the_session_is_ended_whole(self) -> None:
        began = time.monotonic()
        self.run_it("stands", 75, "NOT FINISHED", "was ended", options=("--hours", "0.002"))   # 7.2 seconds
        self.assertLess(time.monotonic() - began, 30)
        with self.assertRaises(ProcessLookupError):
            os.kill(int((self.place / "standing").read_text()), 0)
        self.assertIn("step done: 1", (self.place / "PROGRESS.md").read_text())

    def test_what_a_session_leaves_running_does_not_pile_up(self) -> None:
        self.run_it("leaves", 75, "ended what round 1 had left running", options=("--hours", "0.1", "--rounds", "1"))
        with self.assertRaises(ProcessLookupError):
            os.kill(int((self.place / "standing").read_text()), 0)

    def test_it_works_in_the_worktree_it_is_given(self) -> None:
        tree = self.place.parent / "tree"
        tree.mkdir()
        (tree / "PROGRESS.md").write_text("another page\n")
        self.run_it("idle", 1, options=("--hours", "0.1", "--in", str(tree)))
        self.assertEqual((tree / "where").read_text(), str(tree))
        self.assertIn(str(self.place / "BRIEF.md"), (tree / "told").read_text())   # it is told where its pages lie

    def test_without_an_order_or_a_limit_nothing_begins(self) -> None:
        self.run_it("works", 2, options=())
        (self.place / "BRIEF.md").write_text("")
        self.run_it("works", 9, "REFUSED", "BRIEF.md")
        self.assertFalse((self.place / "told").exists())

    def test_two_at_one_place_would_overwrite_each_other(self) -> None:
        (self.place / "PROGRESS.md").write_text("step done\n")
        first = subprocess.Popen([sys.executable, ROUNDS, str(self.place), "--hours", "0.005", "--", sys.executable, str(self.place / "agent.py"), "stands"], stdout=subprocess.DEVNULL)
        try:
            while not (self.place / "standing").exists():
                self.assertIsNone(first.poll(), "the first one ended before it had begun its session")
                time.sleep(0.05)
            self.run_it("works", 9, "REFUSED", "already at work")
        finally:
            first.terminate()
            first.wait(30)
        with self.assertRaises(ProcessLookupError):     # who ends rounds.py ends the session it had begun
            os.kill(int((self.place / "standing").read_text()), 0)


if __name__ == "__main__":
    unittest.main()
