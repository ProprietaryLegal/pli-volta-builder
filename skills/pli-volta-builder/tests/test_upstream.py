#!/usr/bin/env python3
"""scripts/upstream.py and the refusal of `campaign.py builder`, against real answers of GitHub (recorded_github.json, played by stub_gh.py).

The list is templates/upstream.json as it lies there. What must come up is what was open for that model when a build of it missed it
(references/lessons.md, "Kernels built that others had already")."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # Python leaves it out where PYTHONSAFEPATH is set
import stub_gh

SKILL = Path(__file__).resolve().parents[1]
ENGINE = "1CatAI/1CatRT"
MISSED = {2341, 2348, 2335, 2334, 2329, 2289, 2261, 2260, 2204}


class Upstream(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name).resolve()
        shutil.copy(SKILL / "templates/upstream.json", self.home)
        self.env = {k: v for k, v in os.environ.items() if k != "VOLTA_CAMPAIGN"} | stub_gh.put(self.home / "bin")

    def do(self, *words: str, want: int = 0) -> str:
        r = subprocess.run([sys.executable, str(SKILL / "scripts" / words[0]), *words[1:]], cwd=self.home, env=self.env, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, want, f"{' '.join(words)}\n{r.stdout}{r.stderr}")
        return r.stdout

    def github(self, change) -> None:
        """From now on the recorded answers with one thing changed."""
        d = json.loads(stub_gh.RECORDED.read_text())
        change(d)
        (self.home / "changed.json").write_text(json.dumps(d))
        self.env["RECORDED_GITHUB"] = str(self.home / "changed.json")

    def judge_all(self, said: str) -> None:
        self.do("upstream.py", "judge", ",".join(rows(said)), "no", "judged by a test")

    def test_what_a_build_missed_comes_up(self) -> None:
        said = self.do("upstream.py", "sweep")
        found = rows(said)
        self.assertEqual({n for n in MISSED if f"{ENGINE}#{n}" not in found}, set())
        self.assertLessEqual({f"{ENGINE}#2177", f"{ENGINE}#2351", f"{ENGINE}#1709"}, found, "issues with figures for this model, also where the unit stands in the head of a table")
        self.assertIn(f"{ENGINE}#2007", found, "an open issue with a figure, older than our base")
        self.assertLessEqual({"Jozkah/1Cat-vLLM:up/glimmer-two-part", "Jozkah/1Cat-vLLM:up/copy-slots"}, found, "branches that are no pull request")
        self.assertIn(f"{ENGINE}#1842", found, "open since long before our base")
        self.assertNotIn("Jozkah/1Cat-vLLM:up/glimmer-one-head", found, "the branch of 2341, once is enough")
        for other in (f"{ENGINE}#2242", f"{ENGINE}#2302", f"{ENGINE}#2317", f"{ENGINE}#2003", "plus1998/1CatRT:main"):
            self.assertNotIn(other, found, "in our base already, another card's kernel, no word of the model, an issue without a figure, nothing of its own")
        kinds = re.findall(r"(?m)^  \S+  (model|shared|unseen), ", said)
        self.assertEqual(kinds, sorted(kinds), "what names the model stands first")
        self.assertRegex(self.do("upstream.py", "table"), rf"(?m)^\| {ENGINE}#2341 at 20ffa221b0 .*\| \*\*open\*\* \|")

    def test_a_builder_may_start_only_after_every_verdict(self) -> None:
        self.assertIn("never read", self.do("upstream.py", "check", want=3))
        said = self.do("upstream.py", "sweep")
        self.assertIn("NOT YET", self.do("upstream.py", "check", want=1))
        self.assertIn("a reason", self.do("upstream.py", "judge", "2341", "no", " ", want=1))
        self.assertIn("no such row", self.do("upstream.py", "judge", "2341,9999", "in", "measured", want=1))
        self.judge_all(said)
        self.assertIn("UPSTREAM IS READ AND JUDGED: 1 on the list and 3 forks", self.do("upstream.py", "check"))
        self.do("upstream.py", "judge", "2341", "later", "waits for the bench")
        self.assertRegex(self.do("upstream.py", "check"), r"1 fit and are not in yet(.|\n)*#2341(.|\n)*waits for the bench")
        self.assertIn("every row is judged", self.do("upstream.py", "sweep"), "a second reading keeps the verdicts")

    def test_a_builder_needs_only_what_is_about_its_work(self) -> None:
        """A whole engine has thousands of rows; one kernel has a handful, and those are judged before its builder starts."""
        self.do("upstream.py", "sweep")
        said = self.do("upstream.py", "check", "--about", "Attention,rope", want=1)
        self.assertEqual(rows(said), {f"{ENGINE}#2261", f"{ENGINE}#2289"}, "by the folder of its files, by its title")
        self.assertIn("16 more are open and not about this", said)
        self.do("upstream.py", "judge", "2261,2289", "later", "the builder of attention takes them in")
        self.assertIn("about attention, rope", self.do("upstream.py", "check", "--about", "attention,rope"))
        self.assertIn("NOT YET", self.do("upstream.py", "check", want=1), "the whole list is another question")
        self.assertIn("no row", self.do("upstream.py", "check", "--about", "atention", want=3), "nothing found may be a slip of the pen")

    def test_one_reason_for_many_rows(self) -> None:
        """A star stands for the rest of a name; only what is open gets the verdict."""
        self.do("upstream.py", "sweep")
        self.do("upstream.py", "judge", "2334", "in", "measured here")
        said = self.do("upstream.py", "judge", f"{ENGINE}#*", "no", "the scheduler of an engine that this build does not run", "--in", "crates/onecat-engine/")
        self.assertEqual({int(n) for n in re.findall(r"#(\d+): no", said)}, {2335, 2329, 2260})
        self.assertEqual(rows(self.do("upstream.py", "sweep")) & {f"{ENGINE}#{n}" for n in (2334, 2335, 2329, 2260, 2261)}, {f"{ENGINE}#2261"})
        self.assertIn("no open row", self.do("upstream.py", "judge", f"{ENGINE}#*", "no", "a reason", "--in", "crates/onecat-engine/", want=1))

    def test_a_head_that_moves_opens_its_row_again(self) -> None:
        def on_the_27th(d: dict) -> None:
            for name, answer in d["answers"].items():
                if name.startswith(f"{ENGINE} ") and "pullRequests" in name:
                    there = answer["data"]["repository"]["pullRequests"]
                    there["nodes"] = [x | d["earlier_2204"] if x["number"] == 2204 else x for x in there["nodes"] if x["number"] == 2204 or x["updatedAt"] < "2026-12-28"]
        self.github(on_the_27th)
        self.judge_all(self.do("upstream.py", "sweep"))
        self.do("upstream.py", "judge", "2204", "in", "reading 4 to 7 % faster")
        self.do("upstream.py", "check")
        self.env["RECORDED_GITHUB"] = str(stub_gh.RECORDED)   # and the next morning
        self.assertEqual(rows(self.do("upstream.py", "sweep")), {f"{ENGINE}#{n}" for n in (2204, 2061, 2334)}, "it moved, two are new, the rest keeps its verdict")
        self.assertIn("moved since it was judged: in at 29d30dd66f (reading 4 to 7 % faster), now 590ccb7271", self.do("upstream.py", "check", want=1))
        self.do("upstream.py", "judge", "2061,2334", "later", "read today")
        self.do("upstream.py", "judge", "2204", "in", "the new part taken in too, measured")
        self.do("upstream.py", "check")
        self.assertIn("it has moved since", self.do("upstream.py", "judge", "2204", "in", "what we have", "--at", "29d30dd66f"))
        self.do("upstream.py", "check", want=1)

    def test_what_could_not_be_read_is_never_nothing_new(self) -> None:
        self.judge_all(self.do("upstream.py", "sweep"))
        for lost in ("Jozkah/1Cat-vLLM refs", f"{ENGINE} issues", f"{ENGINE} licenseInfo"):
            self.github(lambda d: d["answers"].pop(lost))
            said = self.do("upstream.py", "sweep", want=3)
            self.assertRegex(said, r"NOT READ  \S+: gh: Not Found \(HTTP 404\)")
            self.assertNotIn("every row is judged", said)
            self.assertIn("INCONCLUSIVE", self.do("upstream.py", "check", want=3))
        self.env["PATH"] = str(self.home)   # no gh at all
        self.assertIn("there is no gh here", self.do("upstream.py", "sweep", want=3))

    def test_repositories_are_read_side_by_side(self) -> None:
        self.github(lambda d: d["answers"].update({k.replace(ENGINE, "1CatAI/Twin"): v for k, v in d["answers"].items() if ENGINE in k}))
        good = json.loads((self.home / "upstream.json").read_text())
        paths = good["repositories"][ENGINE]
        (self.home / "upstream.json").write_text(json.dumps(good | {"repositories": {ENGINE: paths, "1CatAI/Twin": paths}}))
        (self.home / "meet").mkdir()
        self.env["MEET_AT"] = str(self.home / "meet")
        found = rows(self.do("upstream.py", "sweep"))
        numbers = {repo: {n.split("#")[1] for n in found if n.startswith(f"{repo}#")} for repo in (ENGINE, "1CatAI/Twin")}
        self.assertLessEqual({str(n) for n in MISSED}, numbers[ENGINE])
        self.assertEqual(numbers[ENGINE], numbers["1CatAI/Twin"], "neither reading lost what the other wrote")
        del self.env["MEET_AT"]
        (self.home / "upstream.json").write_text(json.dumps(good | {"repositories": {"nobody/nothing": [], ENGINE: paths}}))
        (self.home / "upstream.rows.json").unlink()
        self.assertLessEqual({f"{ENGINE}#{n}" for n in MISSED}, rows(self.do("upstream.py", "sweep", want=3)), "what could be read is kept beside one that could not")

    def test_a_branch_is_shown_once_and_never_lost(self) -> None:
        """Its tip may be the head of a request in another repository on the list: of one that is not ours by its files, and of one that is."""
        branch = "Jozkah/1Cat-vLLM:up/copy-slots"
        tip = next(x["target"]["oid"] for x in json.loads(stub_gh.RECORDED.read_text())["answers"]["Jozkah/1Cat-vLLM refs"]["data"]["repository"]["refs"]["nodes"] if x["name"] == "up/copy-slots")
        whole = {"pageInfo": {"hasNextPage": False, "endCursor": None}}

        def other(title: str):
            request = {"number": 7, "title": title, "state": "OPEN", "updatedAt": "2026-12-28T06:00:00Z", "mergedAt": None, "headRefOid": tip, "headRefName": "slots", "author": {"login": "x"},
                       "headRepository": {"nameWithOwner": "x/other"}, "files": {"totalCount": 1, "nodes": [{"path": "docs/slots.md"}]}}
            empty = {"data": {"repository": {"issues": whole | {"nodes": []}, "refs": whole | {"nodes": []}}}}
            return {"x/other licenseInfo": {"data": {"repository": {"licenseInfo": None, "defaultBranchRef": {"target": {"oid": "f" * 40}}}}},
                    **{f"x/other {k}": {"data": {"repository": {"pullRequests": whole | {"nodes": [request]}}}} for k in ("pullRequests", "open pullRequests")},
                    "x/other history": {"data": {"repository": {"defaultBranchRef": {"target": {"history": whole | {"nodes": []}}}}}},
                    **{f"x/other {k}": empty | {"data": {"repository": {k.split()[-1]: whole | {"nodes": []}}}} for k in ("refs", "issues", "open issues")}}
        good = json.loads((self.home / "upstream.json").read_text())
        both = json.dumps(good | {"repositories": {**good["repositories"], "x/other": []}})
        (self.home / "upstream.json").write_text(both)
        self.github(lambda d: d["answers"].update(other("copy slots")))
        self.assertIn(branch, rows(self.do("upstream.py", "sweep")), "the request with the same tip is not ours, so nobody would see this branch")
        self.github(lambda d: d["answers"].update(other("glimmer: copy slots")))
        found = rows(self.do("upstream.py", "sweep"))
        self.assertIn("x/other#7", found)
        self.assertNotIn(branch, found, "read before the request that now shows the same commit: once is enough")
        (self.home / "upstream.json").write_text(json.dumps(good))
        self.assertIn(branch, rows(self.do("upstream.py", "sweep")), "that repository is no longer on the list, so nobody would see this commit")

    def test_a_name_of_digits_is_asked_for_as_a_name(self) -> None:
        good = json.loads((self.home / "upstream.json").read_text())
        (self.home / "upstream.json").write_text(json.dumps(good | {"repositories": {"1CatAI/123": []}}))
        self.assertIn("Could not resolve to a Repository with the name '1CatAI/123'", self.do("upstream.py", "sweep", want=3))

    def test_a_fork_that_was_taken_away_is_no_hindrance(self) -> None:
        self.github(lambda d: d["answers"].update({"plus1998/1CatRT refs": {"error": "gh: Could not resolve to a Repository with the name 'plus1998/1CatRT'."}}))
        self.judge_all(self.do("upstream.py", "sweep"))
        self.do("upstream.py", "check")

    def test_yesterdays_reading_is_too_old(self) -> None:
        self.judge_all(self.do("upstream.py", "sweep"))
        file = self.home / "upstream.rows.json"
        d = json.loads(file.read_text())
        d["readings"][ENGINE]["at"] = (datetime.now(timezone.utc) - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
        file.write_text(json.dumps(d))
        self.assertIn(f"{ENGINE}: read 3.0 hours ago, 2 are allowed", self.do("upstream.py", "check", want=1))
        self.do("upstream.py", "check", "--hours", "4")

    def test_a_list_that_cannot_be_used_says_why(self) -> None:
        good = json.loads((self.home / "upstream.json").read_text())
        for change, want in (({"since": "last week"}, "a moment is needed"), ({"words": []}, "words must name this model"), ({"repositories": {"1CatRT": []}}, "must be owner/name"), ({"repos": {}}, "exactly these fields")):
            (self.home / "upstream.json").write_text(json.dumps(good | change))
            self.assertIn(want, self.do("upstream.py", "sweep", want=1))
            self.do("upstream.py", "check", want=3)

    @unittest.skipIf(shutil.which("git") is None, "needs git")
    def test_no_builder_before_the_sweep(self) -> None:
        self.env |= {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"} | {f"GIT_{who}_{what}": "t" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}
        for name in ("GIT_DIR", "GIT_INDEX_FILE"):
            self.env.pop(name, None)
        for words in (["init", "-q", "engine"], ["-C", "engine", "commit", "-q", "--allow-empty", "-m", "the engine"]):
            subprocess.run(["git", *words], cwd=self.home, env=self.env, check=True)
        settings = json.loads((SKILL / "templates/campaign.json").read_text())
        file = self.home / "campaign.json"
        file.write_text(json.dumps({k: v for k, v in settings.items() if k != "upstream"}))
        self.assertIn("REFUSED: no builder: the settings have no `upstream` part", self.do("campaign.py", "builder", "gate", want=1))
        file.write_text(json.dumps(settings))
        self.assertRegex(self.do("campaign.py", "builder", "gate", want=1), r"REFUSED(.|\n)*exit 3(.|\n)*never read")
        said = self.do("upstream.py", "sweep")
        self.assertRegex(self.do("campaign.py", "builder", "gate", want=1), rf"REFUSED(.|\n)*{ENGINE}#2341(.|\n)*NOT YET")
        self.assertFalse((self.home / "worktrees").exists(), "a refusal leaves nothing behind")
        self.judge_all(said)
        self.assertIn("branch exp/gate", self.do("campaign.py", "builder", "gate"))


def rows(said: str) -> set[str]:
    return set(re.findall(r"(?m)^  (\S+)  (?:model|shared|unseen), ", said))


if __name__ == "__main__":
    unittest.main()
