#!/usr/bin/env python3
"""lanes.py as it is started, with a stand-in for the agent that speaks as Codex does (one JSON object a line), a real git repository and a tmux of its
own (another socket: nobody's sessions are touched). What is expected is what the head of lanes.py promises."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from collections.abc import Callable
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))              # Python leaves it out where PYTHONSAFEPATH is set
import stub_gh

LANES = str(HERE.parent / "scripts/lanes.py")
# It writes down what it heard, then does what the lines of its order say, one after another.
AGENT = r'''
import json, os, subprocess, sys, time
from pathlib import Path
words, order = sys.argv[1:], sys.stdin.read()
folder = Path(words[words.index("--folder") + 1])
thread = words[words.index("resume") + 1] if "resume" in words else "019b-a-new-thread"
print(json.dumps({"type": "thread.started", "thread_id": thread}), flush=True)
with (folder / "heard").open("a") as f:
    f.write(json.dumps({"thread": thread, "order": order, "in": os.getcwd(), "level": words[words.index("--level") + 1]}) + "\n")
diary = lambda line: (folder / "PROGRESS.md").open("a").write(f"- {line}\n")
for line in order.splitlines():
    what, _, rest = line.partition(" ")
    if what == "WAIT":
        while not (folder / rest).exists():
            time.sleep(0.02)
    if what == "DIARY":
        diary(rest)
    if what == "COMMIT":
        Path(rest).write_text("new\n")
        subprocess.run(["git", "add", rest], check=True)
        subprocess.run(["git", "commit", "-q", "-m", rest], check=True)
    if what == "LEAVE":
        Path(rest).write_text("not committed\n")
    if what == "STOP":
        (folder / "STOP").write_text(rest)
    if what == "FAIL":
        print("stream error: the week's allowance is used up")
        sys.exit(int(rest))
print("done as told")
'''


class Lanes(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name).resolve()
        self.tmux = ["tmux", "-S", str(self.home / "socket"), "-f", "/dev/null"]
        self.addCleanup(lambda: subprocess.run([*self.tmux, "kill-server"], capture_output=True))      # runs first: the one server behind this socket
        self.env = {k: v for k, v in os.environ.items() if k not in ("TMUX", "VOLTA_CAMPAIGN") and not k.startswith("GIT_")} | {
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.org", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.org",
            "CODEX_HOME": str(self.home / "codex")}
        (self.home / "agent.py").write_text(AGENT)
        (self.home / "engine").mkdir()
        for words in (["init", "-q", "-b", "main"], ["commit", "-q", "--allow-empty", "-m", "the engine"]):
            self.git("engine", *words)
        (self.home / "ORDERS.md").write_text("Every command has a time limit.\n")
        agent = [sys.executable, str(self.home / "agent.py"), "--folder", "{folder}", "--level", "{level}"]
        d = json.loads((HERE.parent / "templates/campaign.json").read_text())
        self.upstream = d.pop("upstream")
        d["lanes"] = {"engine": "engine", "worktrees": "worktrees", "rules": "ORDERS.md", "level": "high", "start": agent, "go_on": [*agent, "resume", "{thread}"], "tmux": self.tmux}
        (self.home / "campaign.json").write_text(json.dumps(d))

    def git(self, where: str, *words: str) -> str:
        return subprocess.run(["git", "-C", str(self.home / where), *words], env=self.env, check=True, capture_output=True, text=True).stdout.strip()

    def do(self, *words: str, want: int = 0) -> str:
        r = subprocess.run([sys.executable, LANES, *words], cwd=self.home, env=self.env, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, want, f"{' '.join(words)}\n{r.stdout}{r.stderr}")
        return r.stdout

    def brief(self, name: str, *lines: str) -> None:
        (self.home / "lanes" / name).mkdir(parents=True, exist_ok=True)
        (self.home / "lanes" / name / "BRIEF.md").write_text("\n".join(lines) + "\n")

    def until(self, so: Callable[[], object], what: str) -> None:
        end = time.monotonic() + 60
        while not so():
            self.assertLess(time.monotonic(), end, f"{what}: not so after a minute\n{self.do('list')}")
            time.sleep(0.05)

    def heard(self, name: str) -> list[dict]:
        page = self.home / "lanes" / name / "heard"
        return [json.loads(line) for line in page.read_text().splitlines()] if page.exists() else []

    def state(self, name: str) -> str:
        return next((line for line in self.do("list").splitlines() if line.split()[:1] == [name]), "")

    def ended(self, name: str) -> None:
        self.until(lambda: re.search(r" (ended|ENDED|DIED|FINISHED)", self.state(name)), f"{name} has ended")

    def test_a_lane_from_its_start_to_its_close(self) -> None:
        self.brief("gate", "Make the gate faster.", "COMMIT gate.c", "WAIT go", "DIARY READY 3f2a1c9: 12 tests pass")
        self.do("start", "gate", "--builds", "attention", want=9)                        # there is no list of what others have
        self.assertFalse((self.home / "worktrees/gate").exists())
        self.do("start", "gate", "--takes-in", "owner/engine#12", "--level", "max")
        self.until(lambda: self.heard("gate"), "the agent has heard its order")
        first = self.heard("gate")[0]
        self.assertLess(first["order"].index("Every command has a time limit."), first["order"].index("Make the gate faster."), "the rules of all, then its own order")
        self.assertRegex(first["order"], r"OWNER(.|\n)*before each new step", "how an order reaches it later")
        self.assertEqual((first["in"], first["level"]), (str(self.home / "worktrees/gate"), "max"))
        self.assertRegex(self.state("gate"), r"^gate +1 +works ")
        self.assertIn("gate works", self.do("start", "gate", "--takes-in", "owner/engine#12", want=9))
        self.assertIn("still works", self.do("close", "gate", want=9))
        (self.home / "lanes/gate/go").touch()
        self.ended("gate")
        self.assertRegex(self.state("gate"), r"^gate +1 +ended .+ READY 3f2a1c9: 12 tests pass")
        self.assertIn("at work: 0; ended and not closed: 1; gone wrong: 0", self.do("list"))
        self.assertIn("1 commit that the engine has not", self.do("close", "gate", want=9))
        self.git("engine", "merge", "-q", "gate")
        self.do("close", "gate")
        self.assertFalse((self.home / "worktrees/gate").exists())
        self.assertTrue((self.home / "lanes/gate/PROGRESS.md").exists(), "what it wrote stays")
        self.assertEqual(self.state("gate"), "", "a closed lane is no longer in the way")
        self.assertRegex(self.do("list", "--all"), r"(?m)^gate +1 +closed ")
        self.do("say", "gate", "joined with the others it changes an answer\nDIARY found it")          # what was closed goes on where it was: its thread, its branch, its tree
        self.ended("gate")
        again = self.heard("gate")[1]
        self.assertEqual((again["in"], again["thread"]), (str(self.home / "worktrees/gate"), "019b-a-new-thread"))
        self.assertTrue((self.home / "worktrees/gate/gate.c").exists())
        self.assertRegex(self.state("gate"), r"^gate +2 +ended .+ found it")

    def test_nobody_builds_before_what_others_have_is_judged(self) -> None:
        """Against real answers of GitHub; the words are of the title of one request that a real build had missed (references/lessons.md)."""
        self.env |= stub_gh.put(self.home / "bin")
        self.brief("gate", "DIARY built")
        self.assertIn("the settings have no `upstream` part", self.do("start", "gate", "--builds", "sampled round", want=9))
        settings = json.loads((self.home / "campaign.json").read_text()) | {"upstream": self.upstream}
        (self.home / "campaign.json").write_text(json.dumps(settings))
        shutil.copy(HERE.parent / "templates/upstream.json", self.home)
        self.assertRegex(self.do("start", "gate", "--builds", "sampled round", want=9), r"exit 3(.|\n)*never read")
        upstream = lambda *words: subprocess.run([sys.executable, str(HERE.parent / "scripts/upstream.py"), *words], cwd=self.home, env=self.env, check=True, capture_output=True)
        upstream("sweep")
        self.assertRegex(self.do("start", "gate", "--builds", "sampled round", want=9), r"1CatAI/1CatRT#2341(.|\n)*NOT YET")
        self.assertFalse((self.home / "worktrees").exists(), "a refusal leaves nothing behind")
        upstream("judge", "2341", "in", "measured here, 2 to 4 % off a round")
        self.do("start", "gate", "--builds", "sampled round")
        self.ended("gate")
        self.assertRegex(self.state("gate"), r"^gate +1 +ended .+ built")
        self.brief("books", "DIARY kept")
        self.assertIn("no row of 18 has bookkeeping in its name, its title or its folder", self.do("start", "books", "--builds", "bookkeeping"), "nobody has it, so it may be built")
        self.ended("books")

    def test_an_order_while_it_works_and_one_after_its_end(self) -> None:
        self.brief("index", "WAIT go", "DIARY laps are done")
        self.do("start", "index", "--takes-in", "owner/engine#12")
        self.until(lambda: self.heard("index"), "it has begun")
        self.do("say", "index", "leave the draft head out")
        page = self.home / "lanes/index/PROGRESS.md"
        self.assertRegex(page.read_text(), r"(?m)^- 20\S+Z OWNER: leave the draft head out$")
        self.assertEqual(len(self.heard("index")), 1, "a lane that works gets no second session")
        self.assertIn("order not answered", self.state("index"))
        (self.home / "lanes/index/go").touch()
        self.ended("index")
        self.assertNotIn("not answered", self.state("index"), "it has written since")
        (self.home / "more.md").write_text("Now the other half.\nDIARY the other half too\n")
        self.do("say", "index", "more.md")
        self.until(lambda: len(self.heard("index")) == 2, "it goes on")
        second = self.heard("index")[1]
        self.assertEqual(second["thread"], "019b-a-new-thread", "in the thread it had")
        self.assertIn("Now the other half.", second["order"])
        self.ended("index")
        self.assertRegex(self.state("index"), r"^index +2 +ended .+ the other half too")

    def test_what_went_wrong_is_seen(self) -> None:
        self.brief("norm", "FAIL 1")
        self.do("start", "norm", "--takes-in", "owner/engine#12")
        self.ended("norm")
        self.assertRegex(self.state("norm"), r"ENDED 1 .+ stream error: the week's allowance is used up")
        self.brief("mask", "WAIT never")
        self.do("start", "mask", "--takes-in", "owner/engine#12")
        self.until(lambda: self.heard("mask"), "it has begun")
        subprocess.run([*self.tmux, "kill-session", "-t", "lane-mask"], check=True)     # as a machine that starts again does it
        self.until(lambda: " DIED " in self.state("mask"), "that it died is seen")
        settings = json.loads((self.home / "campaign.json").read_text())
        settings["lanes"]["start"][0] = "no-such-agent"
        (self.home / "campaign.json").write_text(json.dumps(settings))
        self.do("start", "mask", "--takes-in", "owner/engine#12")
        self.until(lambda: "no-such-agent" in self.state("mask"), "an agent that is not there is named")
        self.assertRegex(self.state("mask"), r"^mask +2 +ENDED 127 ")

    def test_nothing_is_lost_by_closing(self) -> None:
        self.brief("loose", "LEAVE half.c")
        self.do("start", "loose", "--takes-in", "owner/engine#12")
        self.ended("loose")
        self.assertIn("half.c", self.do("close", "loose", want=9))
        (self.home / "worktrees/loose/half.c").unlink()
        self.brief("tried", "COMMIT slower.c")
        self.do("start", "tried", "--takes-in", "owner/engine#12")
        self.ended("tried")
        self.do("close", "tried", "--lost", "2 % slower in every lap")
        self.assertIn("slower.c", self.git("engine", "show", "--stat", "tried"), "its branch stays")
        self.assertIn("2 % slower in every lap", self.do("list", "--all"))

    def test_what_git_ignores_is_not_thrown_away_unsaid(self) -> None:
        """A built library or a recording: git status keeps silent about it, and the tree is taken away with it."""
        (self.home / "engine/.gitignore").write_text("*.so\n")
        self.git("engine", "add", ".gitignore")
        self.git("engine", "commit", "-q", "-m", "ignore libraries")
        self.brief("gate", "LEAVE lib.so")
        self.do("start", "gate", "--takes-in", "owner/engine#12")
        self.ended("gate")
        self.assertRegex(self.do("close", "gate", want=9), r"lib\.so(.|\n)*--drop-ignored")
        self.assertTrue((self.home / "worktrees/gate/lib.so").exists())
        self.assertRegex(self.state("gate"), r"^gate +1 +ended ")
        self.do("close", "gate", "--drop-ignored")
        self.assertFalse((self.home / "worktrees/gate").exists())

    def test_a_lane_that_tmux_would_not_begin_never_was(self) -> None:
        """Another campaign on this machine has a lane of that name at work."""
        self.brief("gate", "DIARY done")
        subprocess.run([*self.tmux, "new-session", "-d", "-s", "lane-gate", "sleep 600"], check=True)
        self.assertIn("tmux did not begin", self.do("start", "gate", "--takes-in", "owner/engine#12", want=9))
        self.assertEqual(self.state("gate"), "", "nothing ran, so nothing died")
        self.assertIn("gone wrong: 0", self.do("list"))
        subprocess.run([*self.tmux, "kill-session", "-t", "lane-gate"], check=True)
        self.do("start", "gate", "--takes-in", "owner/engine#12")
        self.ended("gate")
        self.assertRegex(self.state("gate"), r"^gate +1 +ended .+ done")

    def test_what_builds_nothing_gets_no_tree_and_a_missing_order_is_no_order(self) -> None:
        self.do("start", "reader", "--builds-nothing", want=9)
        self.brief("reader", "DIARY read")
        self.do("start", "reader", "--builds-nothing")
        self.ended("reader")
        self.assertEqual(self.heard("reader")[0]["in"], str(self.home / "lanes/reader"))
        self.assertFalse((self.home / "worktrees").exists())
        self.do("close", "reader")
        self.assertIn("no lane", self.do("say", "gtae", "words", want=9))

    def test_a_long_job_goes_in_rounds(self) -> None:
        """The same start with --hours is rounds.py: fresh sessions, each reads the diary; what is said to it lies there."""
        self.brief("long", "Bring it near the limit.")
        (self.home / "agent.py").write_text(AGENT.replace("for line in order.splitlines():", "said = (folder / 'PROGRESS.md').read_text()\nfor line in (['DIARY one more step'] if said.count('one more step') < 2 else ['DIARY enough', 'STOP at 96 %']):"))
        self.do("start", "long", "--takes-in", "owner/engine#12", "--hours", "0.1")
        self.ended("long")
        self.assertEqual(len(self.heard("long")), 3)
        self.assertRegex(self.state("long"), r"^long +1 +FINISHED .+ enough")
        self.assertIn("at 96 %", (self.home / "lanes/long/run-1.out").read_text())

    def test_the_weeks_allowance_as_codex_wrote_it_down(self) -> None:
        """A line of a real record of December 2026, its times moved."""
        record = self.home / "codex/sessions/2026/12/29/rollout-1.jsonl"
        record.parent.mkdir(parents=True)
        limits = {"limit_id": "codex", "primary": {"used_percent": 93.0, "window_minutes": 10080, "resets_at": int(time.time()) + 90000}, "secondary": None, "plan_type": "pro"}
        record.write_text(json.dumps({"type": "event_msg", "payload": {"type": "token_count", "info": None, "rate_limits": limits}}) + "\n" + '{"type": "other"}\n')
        self.assertRegex(self.do("list"), r"codex: 93 % of its 7 days used, as of \S+Z; they begin anew in 25 hours")


if __name__ == "__main__":
    unittest.main()
