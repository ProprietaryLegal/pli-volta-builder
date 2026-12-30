#!/usr/bin/env python3
"""Every template that a program reads, filled in and run the way somebody does it who builds a server with them: campaign.json, upstream.json, ORDERS.md,
LANE-BRIEF.md, PROGRESS.md, switches.json, the pages with figures, the commands of PRIVACY.md and of upstream-sources.md. No card. Needs git and tmux.

A stand-in is only what is not ours: GitHub's answers (recorded) and the agent. The templates are taken as they lie there; paths and marks are filled
in, nothing else."""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
T, S = SKILL / "templates", SKILL / "scripts"
sys.path.insert(0, str(SKILL / "tests"))
import stub_gh  # noqa: E402

# Nobody runs these; the repository's tests/test_repository.py looks up every command they name
READ_BY_PEOPLE = {"AGENTS.md", "BUILD-STATE.md", "CLAUDE.md", "CREDITS.md", "HANDOVER.md", "IDEAS.md", "KERNEL-BRIEF.md", "KERNEL-ENTRY.md", "LAUNCHES.md", "OPERATIONS.md",
                  "PLAN.md", "REVIEWER-BRIEF.md", "RULE.md", "state.json"}
RUN_HERE = {"campaign.json", "upstream.json", "switches.json", "PRIVACY.md", "README.template.md", "MODEL-CARD.template.md", "POST.template.md", "PROGRESS.md", "ORDERS.md", "LANE-BRIEF.md"}
# In the place of Codex, with the words of campaign.json: it keeps its order, builds one small thing on its branch, and writes its diary.
CODEX = '''#!/usr/bin/env python3
import re, subprocess, sys
from pathlib import Path
words, order = sys.argv[1:], sys.stdin.read()
assert words[:2] == ["exec", "--json"] and words[-1] == "-" and words[words.index("--effort") + 1] == "high", words
folder = Path(re.search(r"Your diary is (\\S+)/PROGRESS\\.md", order)[1])
(folder / "heard").write_text(order)
Path("gate.py").write_text("one program\\n")
subprocess.run(["git", "add", "gate.py"], check=True)
subprocess.run(["git", "commit", "-q", "-m", "one program"], check=True)
with (folder / "PROGRESS.md").open("a") as f:
    f.write("- READY 1a2b3c4: 12 of 12 numbers equal\\n")
'''


class Files(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory(dir="/tmp" if " " in tempfile.gettempdir() else None)   # the paths in the templates stand without quotes
        self.addCleanup(t.cleanup)
        self.home = Path(t.name).resolve()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k not in ("TMUX", "VOLTA_CAMPAIGN")} | {
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.org", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.org"}
        self.env |= stub_gh.put(self.home / "bin")

    def do(self, *words: str, want: int = 0, cwd: Path | None = None) -> str:
        """A command as a page writes it: the skill's tools by their names."""
        r = subprocess.run([w for x in words for w in ([sys.executable, str(S / x)] if x.endswith(".py") and (S / x).is_file() else [x])], cwd=cwd or self.home, env=self.env, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, want, f"{' '.join(words)}\n{r.stdout}{r.stderr}")
        return r.stdout

    @unittest.skipIf(shutil.which("tmux") is None, "needs tmux")
    def test_a_switch_from_the_brief_to_the_launch_file(self) -> None:
        for name in ("campaign.json", "upstream.json", "ORDERS.md"):
            shutil.copy(T / name, self.home)
        settings = json.loads((self.home / "campaign.json").read_text())
        settings["lanes"]["tmux"] = ["tmux", "-S", str(self.home / "socket"), "-f", "/dev/null"]      # a terminal of the test's own; the rest is the template's
        self.addCleanup(lambda: subprocess.run([*settings["lanes"]["tmux"], "kill-server"], capture_output=True))
        (self.home / "campaign.json").write_text(json.dumps(settings))
        (self.home / "bin/codex").write_text(CODEX)
        (self.home / "bin/codex").chmod(0o755)
        engine, lane = self.home / "engine", self.home / "lanes/gate"
        for d in (engine, lane):
            d.mkdir(parents=True)
        self.do("git", "init", "-q", cwd=engine)
        self.do("git", "commit", "-q", "--allow-empty", "-m", "the engine", cwd=engine)
        shutil.copy(T / "LANE-BRIEF.md", lane / "BRIEF.md")
        self.do("upstream.py", "sweep")
        self.assertIn("REFUSED", self.do("lanes.py", "start", "gate", "--builds", "attention", want=9))
        self.do("upstream.py", "judge", "2261,2289", "no", "this test builds something else")
        self.do("lanes.py", "start", "gate", "--builds", "attention")
        end = time.monotonic() + 60
        while " READY 1a2b3c4" not in (said := self.do("lanes.py", "list")) or "at work: 0" not in said:
            self.assertLess(time.monotonic(), end, said)
            time.sleep(0.1)
        heard = (lane / "heard").read_text()
        for page in ("ORDERS.md", "LANE-BRIEF.md"):
            self.assertIn((T / page).read_text().strip().splitlines()[-1], heard, f"{page} reached the agent whole")
        self.assertIn("the engine has not", self.do("lanes.py", "close", "gate", want=9))
        self.do("git", "merge", "-q", "gate", cwd=engine)
        self.do("lanes.py", "close", "gate")
        self.assertEqual((engine / "gate.py").read_text(), "one program\n")
        listed = json.loads((T / "switches.json").read_text())
        (self.home / "switches.json").write_text(json.dumps(listed))
        self.do("switches.py", "check", "switches.json")
        self.do("switches.py", "arms", "switches.json", "arms")
        self.assertIn("\nEXAMPLE_FAST_GATE=1\n", "\n" + (self.home / "arms/all-on.env").read_text())

    def test_the_example_list_and_the_commands_of_the_launches_page(self) -> None:
        shutil.copy(T / "switches.json", self.home)
        self.do("switches.py", "arms", "switches.json", "arms")
        page = (T / "LAUNCHES.md").read_text()
        for name in set(re.findall(r"`(arms/[\w-]+\.env)`", page)) | {"arms/base.env"}:
            self.assertTrue((self.home / name).is_file(), f"LAUNCHES.md names {name}")
        self.assertIn("NEXT LAUNCH 1: halving-1.env", self.do(*re.search(r"`(switches\.py halve [^`]+)`", page)[1].split()))
        self.assertTrue((self.home / "halving-1.env").is_file())

    def test_the_pages_with_figures(self) -> None:
        """From a bench's figures (test_bench.py shows that it measures these names) and a file with what no bench knows."""
        pages = sorted(T.glob("*.template.md"))
        marks = {m for p in pages for m in re.findall(r"\{\{([^{}:]+)", p.read_text())}
        facts = {"date": "2030-01-02", "commit": "1a2b3c4", "first_start_min": 25, "second_start_min": 11, "experts_gib": 180.2, "rest_gib": 40, "score_a_original": 81.2, "score_a_here": 81.0, "score_a_spread": 0.6}
        measured = {m: 1234.5 for m in marks if re.match("(read|turn|write|together)_", m)} | {m: "2030-01-01" for m in marks if m.startswith("bench_")} | {m: 8000 for m in marks if m == "chat_context"}
        self.assertEqual(marks - set(measured), set(facts), "a mark that nobody can fill, or a fact that no page asks for")
        (self.home / "results.json").write_text(json.dumps(measured))
        (self.home / "facts.json").write_text(json.dumps(facts))
        for p in pages:
            out = self.home / "out" / p.name.replace(".template", "")
            if set(facts) & set(re.findall(r"\{\{([^{}:]+)", p.read_text())):
                self.assertIn("NOT WRITTEN", self.do("fill_page.py", "fill", str(p), "results.json", "--out", str(out), want=1))
                self.assertFalse(out.exists())
            self.do("fill_page.py", "fill", str(p), "results.json", "facts.json", "--out", str(out))
            self.assertIn("1,234", out.read_text())
        self.assertIn(f"no open mark in {len(pages)} files", self.do("fill_page.py", "check", "out"))

    def test_the_commands_of_the_privacy_page(self) -> None:
        tree, outside = self.home / "tree", self.home / "outside"
        for folder in (tree, outside):
            folder.mkdir()
        (outside / "deny.txt").write_text("cellar-host\n")
        (tree / "README.md").write_text("A build.\n")
        self.do("git", "init", "-q", cwd=tree)
        self.do("git", "add", "README.md", cwd=tree)
        self.do("git", "commit", "-q", "-m", "The build", cwd=tree)
        lines = re.search(r"```bash\n(.*?)```", (T / "PRIVACY.md").read_text(), re.S)[1].splitlines()
        self.assertEqual(len(lines), 4)

        def codes(commits: str) -> list[int]:
            marks = (("<tree>", str(tree)), ("<path>", str(outside)), ("<range>", commits), ("python3 boundary_check.py", shlex.join([sys.executable, str(S / "boundary_check.py")])))
            out = []
            for line in lines:
                for old, new in marks:
                    line = line.replace(old, new)
                out.append(subprocess.run(["bash", "-c", line], cwd=tree, env=self.env, capture_output=True, text=True, timeout=60).returncode)
            return out

        self.assertEqual(codes("HEAD"), [0, 0, 0, 0])
        self.do("git", "commit", "-q", "--allow-empty", "-m", "Measured on cellar-host", cwd=tree)
        self.assertEqual(codes("HEAD"), [0, 0, 1, 0], "the second time as well: a commit message names a host")
        self.assertEqual(codes("HEAD..HEAD"), [0, 0, 3, 0], "no commit is no pass")

    def test_the_commands_that_bring_a_pull_request_here(self) -> None:
        """The two git lines of upstream-sources.md, on a repository made here: they show the request's own commits, and what is new once its head has moved."""
        take, moved = re.findall(r"^git fetch https://github\.com/1CatAI/1CatRT .*$", (SKILL / "references/upstream-sources.md").read_text(), re.M)
        theirs, mine = self.home / "theirs", self.home / "mine"
        for d in (theirs, mine):
            d.mkdir()
            self.do("git", "init", "-q", "-b", "main", cwd=d)

        def commit(branch: str, text: str, message: str) -> str:
            self.do("git", "checkout", "-q", *branch.split(), cwd=theirs)
            (theirs / "kernel.cu").write_text(text)
            self.do("git", "add", "kernel.cu", cwd=theirs)
            self.do("git", "commit", "-q", "-m", message, cwd=theirs)
            if "request" in branch:
                self.do("git", "update-ref", "refs/pull/7/head", "HEAD", cwd=theirs)
            return self.do("git", "rev-parse", "HEAD", cwd=theirs).strip()

        def run(line: str) -> str:
            for mark, word in (("https://github.com/1CatAI/1CatRT", str(theirs)), ("<N>", "7"), ("<commit taken, all 40 characters>", taken), ("<commit taken>", taken)):
                line = line.replace(mark, word)
            return self.do("bash", "-c", line, cwd=mine)

        commit("-B main", "rows\n", "the engine")
        tiles = "".join(f"tile {i}\n" for i in range(12))
        taken = commit("-B request main", "rows\n" + tiles, "tiles of 8 rows")
        self.assertRegex(run(take), r"\A[0-9a-f]+ tiles of 8 rows\n\Z")
        commit("main", "rows\nwarps\n", "warps")          # its author puts it onto a newer main, and adds a line
        commit("-B request main", "rows\nwarps\n" + tiles + "and their ends\n", "tiles of 8 rows")
        self.assertRegex(run(take), r"\A[0-9a-f]+ tiles of 8 rows\n\Z")
        self.assertIn("+and their ends", run(moved))

    def test_none_is_left_out(self) -> None:
        self.assertEqual({p.name for p in T.iterdir()}, RUN_HERE | READ_BY_PEOPLE, "a new template is filled in and run here, or stands among those that only people read")


if __name__ == "__main__":
    unittest.main()
