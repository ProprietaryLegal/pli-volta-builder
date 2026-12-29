#!/usr/bin/env python3
"""rounds.py with a stand-in for the agent: a program that reads its order, works or does not, and ends. No agent, no card, no net. The door is the
real cards.py, before the pretended cards of test_cards.py."""
from __future__ import annotations

import os
import shlex
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_cards  # noqa: E402

ROUNDS = str(Path(__file__).resolve().parents[1] / "scripts/rounds.py")
# The agent keeps nothing in its head: all it knows is what it is told and what lies on the disk. The word behind it is its mood today.
AGENT = r'''
import json, os, signal, subprocess, sys, time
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
if mood == "deaf":
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
if mood in ("stands", "deaf") and steps == 1:
    Path("standing").write_text(str(os.getpid()))
    time.sleep(120)
if mood == "leaves":
    Path("standing").write_text(str(subprocess.Popen(["sleep", "120"]).pid))
if mood == "leaves an orphan":      # in a process session of its own, as an agent's shell tool starts it, and its parent is gone at once
    Path("standing").write_bytes(subprocess.check_output(["sh", "-c", "setsid sleep 120 > /dev/null 2>&1 & echo $!"]))
if mood == "measures":              # behind a shell that would go on with something else, and a limit that hands a signal on
    subprocess.Popen(["sh", "-c", f"timeout 300 {os.environ['DOOR']}; touch went-on"], start_new_session=True)
    while not Path(os.environ["STORY"]).exists():
        time.sleep(0.05)
if mood == "watches it":
    Path("standing").write_text(str(os.getpid()))
    subprocess.run(["sh", "-c", os.environ["DOOR"] + "; touch went-on"])
if mood == "wipes":
    page.write_text("")
    sys.exit()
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

    def run_it(self, mood: str, want: int, *words: str, options: tuple[str, ...] = ("--hours", "0.1"), **env: str) -> str:
        r = subprocess.run([sys.executable, ROUNDS, str(self.place), *options, "--", sys.executable, str(self.place / "agent.py"), mood], capture_output=True, text=True, timeout=90, env=os.environ | env)
        self.assertEqual(r.returncode, want, r.stdout + r.stderr)
        for w in words:
            self.assertIn(w, r.stdout)
        return r.stdout

    def refused(self, *command: str, options: tuple[str, ...] = (), want: str) -> None:
        r = subprocess.run([sys.executable, ROUNDS, str(self.place), "--hours", "0.1", *options, "--", *command], capture_output=True, text=True, timeout=90)
        self.assertEqual((r.returncode, r.stderr), (9, ""))
        self.assertIn(f"REFUSED: {want}", r.stdout)
        self.assertFalse((self.place / "rounds/001").exists())

    def begin(self, mood: str, **env: str) -> subprocess.Popen[str]:
        """rounds.py with a session that will not end by itself."""
        (self.place / "PROGRESS.md").write_text("step done\n")
        p = subprocess.Popen([sys.executable, ROUNDS, str(self.place), "--hours", "1", "--", sys.executable, str(self.place / "agent.py"), mood], stdout=subprocess.PIPE, text=True, env=os.environ | env)
        self.addCleanup(p.communicate)
        self.addCleanup(p.kill)
        self.until(lambda: p.poll() is not None or (self.place / "standing").exists())
        self.assertIsNone(p.poll(), "it ended before its session had begun")
        self.until(lambda: (self.place / "standing").read_text() != "")
        return p

    def until(self, so: Callable[[], bool], seconds: float = 60) -> None:
        last = time.monotonic() + seconds
        while not so():
            self.assertLess(time.monotonic(), last, f"not so after {seconds} s")
            time.sleep(0.05)

    def standing(self) -> bool:
        """Does the process live whose number the session wrote down?"""
        stat = Path(f"/proc/{int((self.place / 'standing').read_text())}/stat")
        try:
            return stat.read_text().rsplit(")", 1)[1].split()[0] != "Z"
        except OSError:
            return False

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
        self.assertFalse(self.standing())
        self.assertIn("step done: 1", (self.place / "PROGRESS.md").read_text())

    def test_what_a_session_leaves_running_does_not_pile_up(self) -> None:
        for mood in ("leaves", "leaves an orphan"):
            with self.subTest(mood):
                self.run_it(mood, 75, "had left running", options=("--hours", "0.1", "--rounds", "1"))
                self.assertFalse(self.standing())

    def test_a_run_at_the_door_goes_on_when_its_round_has_ended(self) -> None:
        door = test_cards.Door()
        door.setUp()
        self.addCleanup(door.tearDown)
        said = {"DOOR": shlex.join([sys.executable, str(test_cards.CARDS), *door.words("long", "go")]), "STORY": str(door.f / "story"), "VOLTA_CAMPAIGN": door.env["VOLTA_CAMPAIGN"]}
        for mood in ("measures", "watches it"):
            with self.subTest(mood):
                if mood == "measures":
                    self.run_it(mood, 75, "had left running", options=("--hours", "0.1", "--rounds", "1"), **said)
                else:                                             # the session itself stands before the door when rounds.py is told to end
                    p = self.begin(mood, **said)
                    door.wait_for("long")
                    p.terminate()
                    self.assertEqual(p.wait(60), 75)
                    self.assertFalse(self.standing())
                self.assertIsNone(door.story()["long"][1])        # begun and not ended
                door.go()
                door.until("the door has let it go", lambda: "\tFREE\t" in (door.f / "state/ledger.tsv").read_text())
                self.assertIn("long exit 0", (door.f / "state/ledger.tsv").read_text())
                self.assertFalse((self.place / "went-on").exists())     # the shell that waited for it is gone
                for used in ("story", "go", "state/ledger.tsv"):
                    (door.f / used).unlink()

    def test_who_ends_it_ends_its_session_and_reads_how_it_stands(self) -> None:
        for number in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):     # kill, Ctrl-C, the terminal closed
            with self.subTest(number.name):
                p = self.begin("stands")
                p.send_signal(number)
                said = p.communicate(timeout=60)[0]
                self.assertEqual(p.returncode, 75, said)
                self.assertRegex(said.splitlines()[-1], rf"^NOT FINISHED after 1 round: it was told to end \({number.name}\)")
                self.assertFalse(self.standing())
                self.assertIn("\tended\t", (self.place / "rounds/LEDGER.tsv").read_text().splitlines()[-1])
                (self.place / "standing").unlink()

    def test_a_terminal_that_was_not_to_matter_does_not(self) -> None:
        before = signal.signal(signal.SIGHUP, signal.SIG_IGN)             # what nohup does
        try:
            p = self.begin("stands")
        finally:
            signal.signal(signal.SIGHUP, before)
        p.send_signal(signal.SIGHUP)
        with self.assertRaises(subprocess.TimeoutExpired):
            p.wait(2)
        self.assertTrue(self.standing())
        p.terminate()
        self.assertEqual(p.wait(60), 75)

    def test_a_second_signal_does_not_leave_the_session_alone(self) -> None:
        p = self.begin("deaf")                                            # it hears no SIGTERM and is ended by force after ten seconds
        p.terminate()
        time.sleep(2)
        p.terminate()
        self.assertEqual(p.wait(60), 75)
        self.assertFalse(self.standing())

    def test_ended_by_force_it_takes_its_session_along(self) -> None:
        p = self.begin("stands")
        p.kill()
        p.wait()
        self.until(lambda: not self.standing(), 20)

    def test_a_round_that_loses_the_page_ends_it_and_the_page_is_kept(self) -> None:
        self.run_it("wipes", 1, "BROKEN OFF", "PROGRESS.md is missing or empty", "rounds/001/progress-before.md")
        self.assertEqual((self.place / "rounds/001/progress-before.md").read_text(), "begun\n")
        self.assertEqual(len(self.told()), 1)

    def test_what_cannot_begin_is_refused_before_it_counts_as_a_round(self) -> None:
        self.refused("no-such-agent", want="no-such-agent is no program")
        self.refused("./agent.py", want="./agent.py is no program")       # it is there, and nobody may run it
        self.refused("true", options=("--in", str(self.place / "nowhere")), want=f"{self.place / 'nowhere'} is no folder")

    def test_it_works_in_the_worktree_it_is_given(self) -> None:
        tree = self.place.parent / "tree"
        tree.mkdir()
        (tree / "PROGRESS.md").write_text("another page\n")
        self.run_it("idle", 1, options=("--hours", "0.1", "--in", str(tree)))
        self.assertEqual((tree / "where").read_text(), str(tree))
        self.assertIn(str(self.place / "BRIEF.md"), (tree / "told").read_text())   # it is told where its pages lie

    def test_without_an_order_or_a_limit_nothing_begins(self) -> None:
        for options in ((), ("--hours", "0"), ("--hours", "nan"), ("--hours", "inf")):
            self.run_it("works", 2, options=options)
        (self.place / "BRIEF.md").write_text("")
        self.run_it("works", 9, "REFUSED", "BRIEF.md")
        self.assertFalse((self.place / "told").exists())

    def test_two_at_one_place_would_overwrite_each_other(self) -> None:
        self.begin("stands")
        self.run_it("works", 9, "REFUSED", "already at work")


if __name__ == "__main__":
    unittest.main()
