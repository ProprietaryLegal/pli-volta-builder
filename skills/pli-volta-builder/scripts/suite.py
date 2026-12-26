#!/usr/bin/env python3
"""suite.py : a large pytest suite in several processes at once, against the failures the untouched engine has too.

  suite.py --parts 8 --out DIR [--base base.failed] [--rest] [--yield QUIETFILE] [--python python3] -- tests/ [pytest options and names]
      The tests are dealt out in chunks, the slowest first by the times of the last run (DIR/times.tsv), and each process takes the
      next chunk when it is free. A file stays whole, for what it prepares is prepared once; only a long one is cut. A test without a
      time counts as the slowest there is, and goes first: it is often one that never came to its end.
      Which tests there are and what became of each is written down by a small pytest plugin of our own (RECORDER), never read from what
      pytest prints: the project's settings, PYTEST_ADDOPTS, colours and other plugins change the print.
      --rest   goes on after a suite that was ended: what has passed at this very commit (DIR/passed.txt) is not run again. It refuses
               where there is no git, or a file was changed or is in no commit, for then nobody can tell what had passed; the run before
               has said so already. (Of the files that git ignores only the tests are seen.)
      --base   names of tests that fail on the untouched engine, one a line. Only a failure that is not among them counts.
               `suite.py ... --write-base base.failed` on the untouched engine writes the file.
      --yield  the suite ends itself (exit 75, no result) as soon as this file exists: the state folder's QUIET, so that a timed run
               on the cards does not share the processors with it.
  suite.py --self-test

It needs pytest (tried with 6.2, 7.4 and 9), and git only for --rest and its self-test.
It writes into DIR alone: collect.log and chunk-N.log are what pytest printed, collect.jsonl and chunk-N.jsonl what the plugin wrote
down, recorder/ is the plugin; passed.txt and times.tsv are for the next run.
Passed is a test whose set-up, call and clearing up have all passed, and no subtest of it has failed.
Exit: 0 nothing new fails, 1 something new fails, 3 INCONCLUSIVE (no list of the tests, none ran, or one has no result), 75 it gave way,
2 usage, or --rest cannot go on.
One thread a process (OMP_NUM_THREADS=1): tests that start many threads each make a machine slower, not faster.
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import itertools
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import NamedTuple

RECORDER = '''"""Written by suite.py: which tests there are, and every report on one, a line of JSON each."""
import json
import os


class Recorder:
    def say(self, *words):
        with open(os.environ["PLI_SUITE_RECORD"], "a") as f:
            f.write(json.dumps(words) + "\\n")

    def pytest_collection_finish(self, session):
        self.say("place", str(session.config.rootpath), [str(x) for x in session.config.args])
        for item in session.items:
            self.say("test", item.nodeid)

    def pytest_collectreport(self, report):
        if report.skipped:
            self.say("skipped", report.nodeid)

    def pytest_runtest_logreport(self, report):
        part = "subtest" if hasattr(report, "context") else report.when
        self.say("report", report.nodeid, part, report.outcome, hasattr(report, "wasxfail"), report.duration)


def pytest_configure(config):
    if not hasattr(config, "workerinput"):   # a worker of pytest-xdist hands its reports to the process that started it
        config.pluginmanager.register(Recorder())
'''


class Report(NamedTuple):
    part: str        # setup, call, teardown or subtest
    outcome: str     # passed, failed, skipped; a plugin may have words of its own
    expected: bool   # the test is marked xfail
    seconds: float


def pytest(a: argparse.Namespace, words: list[str], name: str) -> subprocess.Popen[bytes]:
    """Starts pytest. What it prints goes to DIR/name.log, what our plugin writes down to DIR/name.jsonl."""
    record = a.out / f"{name}.jsonl"
    record.write_text("")
    env = {**os.environ, "OMP_NUM_THREADS": "1", "CUDA_VISIBLE_DEVICES": "", "PYTHONDONTWRITEBYTECODE": "1", "PLI_SUITE_RECORD": str(record),
           "PYTHONPATH": os.pathsep.join(filter(None, [str(a.out / "recorder"), os.environ.get("PYTHONPATH")]))}
    with (a.out / f"{name}.log").open("wb") as f:
        return subprocess.Popen([a.python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "pli_suite_recorder", *words],
                                stdout=f, stderr=subprocess.STDOUT, env=env, start_new_session=True)


def told(record: Path) -> list[list]:
    """What the plugin wrote down. A line that a dying process has left without its end is dropped: the test then has no result."""
    return [json.loads(line) for line in record.read_text().split("\n")[:-1]]


def became(reports: list[Report]) -> str:
    """One word for what became of a test."""
    if any(r.outcome == "failed" for r in reports):
        return "failed"
    last = {r.part: r for r in reports if r.part != "subtest"}   # a plugin that tries again reports a part more than once
    if "teardown" in last and any(r.outcome == "skipped" for r in last.values()):
        return "xfailed" if any(r.expected for r in last.values()) else "skipped"
    if all(x in last and last[x].outcome == "passed" for x in ("setup", "call", "teardown")):
        return "xpassed" if last["call"].expected else "passed"
    return "without a result"


def chunks(tests: list[str], cost: dict[str, float], parts: int) -> list[list[str]]:
    """About four chunks a process, of equal expected time: few enough that the engine's import does not count, many enough to end together.
    More where the names of a chunk would not fit on one command line. Whole files, but one that would fill more than a chunk is cut."""
    unknown = max(cost.values(), default=1.0)
    share = sum(cost.get(t, unknown) for t in tests) / (4 * parts)
    pieces: list[tuple[float, list[str]]] = []
    for _, names in itertools.groupby(tests, key=lambda t: t.split("::")[0]):
        seconds, piece = 0.0, []
        for t in names:
            if piece and seconds + cost.get(t, unknown) > share:
                pieces.append((seconds, piece))
                seconds, piece = 0.0, []
            seconds += cost.get(t, unknown)
            piece.append(t)
        pieces.append((seconds, piece))
    n = max(1, min(len(pieces), max(4 * parts, sum(map(len, tests)) // 250_000)))
    got: list[tuple[float, list[str]]] = [(0.0, []) for _ in range(n)]
    for seconds, piece in sorted(pieces, key=lambda p: -p[0]):
        i = min(range(n), key=lambda i: (got[i][0], len(got[i][1])))   # by the names too: tests that take no time would all go into one
        got[i] = (got[i][0] + seconds, got[i][1] + piece)
    return [names for _, names in sorted(got, key=lambda c: (any(t not in cost for t in c[1]), c[0]), reverse=True)]


def state(tests: set[Path], own: set[Path]) -> str:
    """'commit ...' where every file of the tests' repository is as its commit has it; else, in words, which one is not. `own`: the files
    that this tool writes itself."""
    if not shutil.which("git"):
        return "files of which nobody can tell the commit (there is no program git)"
    git = lambda where, *x: subprocess.run(["git", "--no-optional-locks", "-C", str(where), *x], capture_output=True, text=True, errors="replace")
    tops: dict[str, set[Path]] = collections.defaultdict(set)
    for folder in {f.parent for f in tests}:
        r = git(folder, "rev-parse", "--show-toplevel")
        if r.returncode:
            return f"files of which nobody can tell the commit ({folder}: {r.stderr.strip()})"
        tops[r.stdout.removesuffix("\n")] |= {folder.resolve() / f.name for f in tests if f.parent == folder}
    heads = set()
    for top, mine in sorted(tops.items()):
        head, status = git(top, "rev-parse", "--verify", "-q", "HEAD"), git(top, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all")
        if head.returncode:
            return f"files that no commit has ({top} has no commit yet)"
        if status.returncode:
            return f"files of which nobody can tell the commit ({top}: {status.stderr.strip()})"
        loose = [x[3:] for x in status.stdout.split("\0") if x and Path(top, x[3:]) not in own]
        if loose:
            return f"files that no commit has ({loose[0]}{f' and {len(loose) - 1} more' if loose[1:] else ''})"
        known = git(top, "ls-files", "--error-unmatch", "--", *mine)   # tests in a folder that git ignores are in no commit either
        if known.returncode:
            return f"files that no commit has ({known.stderr.splitlines()[0]})"
        heads.add(head.stdout.strip())
    return "commit " + " ".join(sorted(heads))


def suite(a: argparse.Namespace) -> int:
    out: Path = a.out
    (out / "recorder").mkdir(parents=True, exist_ok=True)
    (out / "recorder/pli_suite_recorder.py").write_text(RECORDER)
    try:
        base = set(a.base.read_text().split("\n")) if a.base else set()
    except (OSError, ValueError) as e:
        print(f"--base cannot be read, nothing ran: {e}")
        return 2
    gives_way = lambda: a.give_way is not None and a.give_way.exists()
    if gives_way():
        print(f"{a.give_way} is there: not started")
        return 75
    code = pytest(a, ["--collect-only", *a.words], "collect").wait()
    listing = told(out / "collect.jsonl")
    every = list(dict.fromkeys(x[1] for x in listing if x[0] == "test"))
    if code != 0 or not every:
        print(f"INCONCLUSIVE: there is no list of the tests, nothing ran (pytest ended with exit {code}); the end of {out / 'collect.log'}:")
        print("\n".join((out / "collect.log").read_text(errors="replace").splitlines()[-15:]))
        return 3
    root, places = next(x[1:] for x in listing if x[0] == "place")
    passed, times = out / "passed.txt", out / "times.tsv"
    own = {p.resolve() for p in (passed, times, out / "recorder/pli_suite_recorder.py", a.base, a.write_base, a.give_way) if p}
    own |= {p for kind in ("collect", "chunk-*") for end in ("log", "jsonl") for p in out.glob(f"{kind}.{end}")}
    now, before = state({Path(root, t.partition("::")[0]) for t in every}, own), set()
    if a.rest:
        at, *names = passed.read_text().split("\n") if passed.exists() else ["no run"]
        if at != now or not now.startswith("commit "):
            print(f"--rest cannot go on: what had passed belongs to {at}, the tests are now {now}. Run all of it, without --rest")
            return 2
        before = set(names) & set(every)
    else:
        passed.write_text(f"{now}\n")
        if not now.startswith("commit "):
            print(f"--rest will not be able to go on from this run: the tests are {now}")
    tests = [t for t in every if t not in before]
    cost = {name: float(s) for s, name in (line.split("\t") for line in times.read_text().splitlines())} if times.exists() else {}
    todo = chunks(tests, cost, a.parts) if tests else []
    options = [w for w in a.words if w not in places and not w.startswith("@")] + [f"--rootdir={root}"]
    print(f"{len(tests)} tests in {len(todo)} chunks, {a.parts} at a time" if tests else f"nothing is left to run: all {len(before)} tests have their pass at {now}", flush=True)
    running: dict[subprocess.Popen[bytes], int] = {}
    reports: dict[str, list[Report]] = {}
    trouble: list[str] = []
    started = 0
    while started < len(todo) or running:
        while started < len(todo) and len(running) < a.parts:
            files = [t.partition("::") for t in todo[started]]
            running[pytest(a, [*options, *(os.path.relpath(Path(root, f)) + x + rest for f, x, rest in files)], f"chunk-{started}")] = started
            started += 1
        if gives_way():
            for p in running:
                os.killpg(p.pid, signal.SIGTERM)
            for p in running:
                p.wait()
            print(f"{a.give_way} appeared: ended, no result")
            return 75
        for p in [p for p in running if p.poll() is not None]:
            i = running.pop(p)
            mine: dict[str, list[Report]] = {}
            for x in told(out / f"chunk-{i}.jsonl"):
                if x[0] == "report":
                    mine.setdefault(x[1], []).append(Report(*x[2:]))
            for name, some in mine.items():
                reports.setdefault(name, []).extend(some)
            words = {name: became(some) for name, some in mine.items()}
            if p.returncode == 0 or (p.returncode == 1 and "failed" in words.values()):
                with passed.open("a") as f:
                    f.writelines(f"{name}\n" for name, word in words.items() if word == "passed")
            else:
                last = (out / f"chunk-{i}.log").read_text(errors="replace").strip().splitlines()[-1:]
                trouble.append(f"chunk {i} ended with exit {p.returncode}{' and no failed test' if p.returncode == 1 else ''}: {''.join(last)[:160]}")
        time.sleep(0.2)
    fate = {t: became(reports.get(t, [])) for t in tests}
    ended = {t: sum(r.seconds for r in reports[t] if r.part != "subtest") for t in tests if fate[t] != "without a result"}
    if ended:
        cost |= ended
        times.write_text("".join(f"{cost[t]:.2f}\t{t}\n" for t in sorted((t for t in every if t in cost), key=lambda t: -cost[t])))
    if lost := [t for t in tests if t not in ended]:
        trouble.append(f"{len(lost)} of {len(tests)} tests have no result, the first is {lost[0]}")
    if not before and not any(r.part == "call" and (r.outcome != "skipped" or r.expected) for some in reports.values() for r in some):
        trouble.append("no test ran")
    failed = {t for t, some in reports.items() if became(some) == "failed"}
    if a.write_base:
        a.write_base.write_text("".join(f"{x}\n" for x in sorted(failed)))
    new = sorted(failed - base)
    print((", ".join(f"{n} {w}" for w, n in sorted(collections.Counter(fate.values()).items(), key=lambda x: (-x[1], x[0]))) or "0 run now") + (f"; {len(before)} had passed before" if a.rest else ""))
    for line in [f"INCONCLUSIVE: {x}" for x in trouble] + [f"NEW FAILURE {x}" for x in new]:
        print(line)
    if whole := [x[1] for x in listing if x[0] == "skipped"]:
        print(f"{len(whole)} files skip themselves whole, none of their tests is counted here: {', '.join(whole[:5])}{' ...' if whole[5:] else ''}")
    if known := sorted(failed & base):
        print(f"{len(known)} fail on the untouched engine too")
    return 1 if new and not a.write_base else 3 if trouble else 0


def self_test() -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parent))   # Python leaves it out where PYTHONSAFEPATH is set
    from campaign import own_git   # only the test needs a file beside this one
    own_git()
    if importlib.util.find_spec("pytest") is None:
        sys.exit("this self-test needs pytest, and there is none here")
    for x in [x for x in os.environ if x.startswith("PYTEST_")]:
        del os.environ[x]
    bad = 0

    def say(words: str, good: bool, seen: object = "") -> None:
        nonlocal bad
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} {words}" + ("" if good else f"\n{seen}"), flush=True)

    with tempfile.TemporaryDirectory() as folder:
        root, repo = Path(folder).resolve(), Path(folder).resolve() / "repo"

        def run(*words: str, at: Path = repo, out: str = "repo/suite", **env: str) -> tuple[int, str]:
            r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--parts", "2", "--out", str(root / out), *words],
                               capture_output=True, text=True, cwd=at, env={**os.environ, **env})
            return r.returncode, r.stdout + r.stderr

        def twice(*words: str) -> list[tuple[int, str]]:
            return [run(*words), run("--rest", *words)]

        def git(*words: str, at: Path = repo) -> None:
            subprocess.run(["git", *words], cwd=at, check=True)

        def commit(words: str, **files: str) -> None:
            for name, text in files.items():
                (repo / f"{name}.py").write_text(text)
            git("add", "-A", "test_b.py", "pytest.ini")
            git("commit", "-q", "--allow-empty", "-m", words)

        repo.mkdir()
        (repo / "pytest.ini").write_text("[pytest]\n")   # with one here, none in a folder above and no conftest.py there is read
        (repo / "test_a.py").write_text("import time\ndef test_good(): pass\ndef test_old(): assert 0\ndef test_new(): assert 0\ndef test_slow(): time.sleep(0.3)\n")
        # It dies in the middle of a line of the record, as on a full drive.
        (repo / "test_dies.py").write_text("import os\ndef test_dies():\n    with open(os.environ['PLI_SUITE_RECORD'], 'a') as f: f.write('[1, ')\n    os._exit(9)\n")
        (root / "QUIET").write_text("")
        (root / "base").write_text("test_a.py::test_old\n")
        base = ("--base", str(root / "base"))
        for words, asked, code, want in (("a new failure among known ones", (*base, "--", "test_a.py"), 1, "NEW FAILURE test_a.py::test_new"),
                                         ("nothing new without it", (*base, "--", "test_a.py", "--deselect=test_a.py::test_new"), 0, "1 fail on the untouched engine too"),
                                         ("a process that dies is no pass", ("--", "test_dies.py"), 3, "1 of 1 tests have no result"),
                                         ("a list of known failures that is not there is told before anything runs", ("--base", str(root / "gone"), "--", "test_a.py"), 2, "nothing ran"),
                                         ("nobody at work is a usage error, not a wait without end", ("--parts", "0", "--", "test_a.py"), 2, "--parts"),
                                         ("it gives way", ("--yield", str(root / "QUIET"), "--", "test_a.py"), 75, "not started")):
            got = run(*asked)
            say(f"{words}: exit {got[0]}", got[0] == code and want in got[1], got[1])
        kept = (repo / "suite/times.tsv").read_text()
        say("the times are kept, slowest first, the quickest too, and none for one that did not end", "test_slow" in kept.splitlines()[0] and "::test_good" in kept and "test_dies" not in kept, kept)

        # which tests there are, and what became of each, whatever pytest prints
        (repo / "test_s.py").write_text("import pytest\ndef test_s(): pytest.skip('no card')\n")
        (repo / "test_w.py").write_text("import pytest\npytest.skip('no card', allow_module_level=True)\n")
        (repo / "test_i.py").write_text("import not_there\ndef test_i(): pass\n")
        for words, asked, code, want in (("a suite in which every test is skipped is no pass", ("--", "test_s.py"), 3, "INCONCLUSIVE: no test ran"),
                                         ("nor is one whose tests cannot be listed", ("--", "test_a.py", "test_i.py"), 3, "INCONCLUSIVE: there is no list"),
                                         ("nor a listing without a test", ("--", "test_a.py", "--markers"), 3, "INCONCLUSIVE: there is no list"),
                                         ("files that skip themselves whole are named", ("--", "test_a.py", "test_w.py"), 1, "1 files skip themselves whole, none of their tests is counted here: test_w.py"),
                                         ("an option and its value reach every process", (*base, "--", "test_a.py", "-k", "good or slow", "--maxfail", "1"), 0, "2 passed")):
            got = run(*asked)
            say(words, got[0] == code and want in got[1], got[1])
        for where, own, asked in (("PYTEST_ADDOPTS", "-v --color=yes", "test_a.py"), ("pytest.ini", "-ra -q", "test_a.py"),
                                  ("pytest.ini", "-qq --color=yes --no-summary", "repo/test_a.py"), ("the words", "-rs", "test_a.py"), ("the words", "--no-summary", "test_a.py")):
            (repo / "pytest.ini").write_text(f"[pytest]\naddopts = {own if where == 'pytest.ini' else ''}\n")
            got = run(*base, "--", asked, *(own.split() if where == "the words" else ()), at=repo if asked == "test_a.py" else root, PYTEST_ADDOPTS=own if where == "PYTEST_ADDOPTS" else "")
            say(f"{own} in {where} hides nothing", got[0] == 1 and "2 failed, 2 passed" in got[1] and "NEW FAILURE test_a.py::test_new" in got[1], got)
        (repo / "pytest.ini").write_text("[pytest]\n")

        # --rest
        for name in ("test_a", "test_dies", "test_s", "test_w", "test_i"):
            (repo / f"{name}.py").unlink()
        (repo / "test_b.py").write_text("from pathlib import Path\ndef test_good(): pass\ndef test_later(): assert Path('../ready').exists()\n")
        ahead = "--rest will not be able to go on from this run"
        got = twice("--", "test_b.py")
        say("--rest: files in no repository have no passes that count", got[1][0] == 2 and "nobody can tell the commit" in got[1][1], got)
        say("the run before it went on without one, and said so", got[0][0] == 1 and "1 failed, 1 passed" in got[0][1] and ahead in got[0][1], got)
        git("init", "-q", ".")
        got = twice("--", "test_b.py")
        say("nor in a repository without a commit", got[1][0] == 2 and "has no commit yet" in got[1][1], got)
        commit("one")
        first = run("--", "test_b.py")
        (root / "ready").write_text("")
        rest = run("--rest", "--", "test_b.py")
        say("--rest runs what has not passed, and that alone", (first[0], rest[0]) == (1, 0) and "1 passed; 1 had passed before" in rest[1] and ahead not in first[1], (first, rest))
        kept = (repo / "suite/times.tsv").read_text()
        say("the times of the others stay", "::test_good" in kept and "::test_later" in kept, kept)
        got = run("--rest", "--", "test_b.py")
        say("then nothing is left, and it says so", got[0] == 0 and "nothing is left to run: all 2 tests have their pass at commit " in got[1], got)
        (repo / "test_new.py").write_text("")
        got = run("--rest", "--", "test_b.py")
        say("a new file that is not in git takes the old passes away", got[0] == 2 and "(test_new.py)" in got[1], got)
        (repo / "test_new.py").unlink()
        got = [run("--rest", "--", "test_b.py", PATH=str(root)), run("--", "test_b.py", PATH=str(root))]
        say("so does a machine without git, where a whole suite runs all the same and says so", [x[0] for x in got] == [2, 0] and "no program git" in got[0][1] and ahead in got[1][1], got)
        (repo / ".git/info/exclude").write_text("venv/\n")
        (repo / "venv").mkdir()
        (repo / "venv/test_h.py").write_text("def test_h(): pass\n")
        got = twice("--", "venv/test_h.py")
        say("so does a test in a folder that git ignores", [x[0] for x in got] == [0, 2] and "venv/test_h.py" in got[1][1], got)
        run("--", "test_b.py")
        (repo / "test_b.py").write_text("def test_good(): assert 0\n")
        got = run("--rest", "--", "test_b.py")
        say("so does a changed file", got[0] == 2 and "(test_b.py)" in got[1], got)
        commit("two")
        got = run("--rest", "--", "test_b.py")
        say("and another commit", got[0] == 2 and "without --rest" in got[1], got)
        git("init", "-q", ".", at=root)   # a campaign folder with a history of its own around the engine's
        git("commit", "-q", "--allow-empty", "-m", "campaign", at=root)
        run("--", "repo/test_b.py", at=root)
        commit("three")
        got = run("--rest", "--", "repo/test_b.py", at=root)
        say("the commit is that of the tests, not of the folder it is started in", got[0] == 2, got)
        fixture = "import pytest\n" "@pytest.fixture\ndef f():\n    yield\n    assert 0\ndef test_x(f): pass\n"
        parts = "import unittest\nclass T(unittest.TestCase):\n    def test_x(self):\n        for i in range(3):\n            with self.subTest('two words', i=i): self.assertNotEqual(i, 1)\n"
        for words, text in (("whose clearing up fails", fixture), ("with a failing subtest", parts)):
            commit(words, test_b=text)
            got = twice("--", "test_b.py")
            say(f"a test {words} has not passed", [x[0] for x in got] == [1, 1] and "1 failed; 0 had passed before" in got[1][1], got)
        named = "import pytest\n" "@pytest.mark.parametrize('p', ['a - 1', 'a - 2'])\ndef test_p(p): assert p {}\n"
        commit("known", test_b=named.format("== 'a - 2'"))
        run("--write-base", str(root / "known"), "--", "test_b.py")
        commit("new", test_b=named.format("== 0"))
        got = run("--base", str(root / "known"), "--", "test_b.py")
        say("a known failure does not hide another whose name begins like its own", got[0] == 1 and "NEW FAILURE test_b.py::test_p[a - 2]" in got[1], got)
        shutil.rmtree(repo / "suite")
        commit("last", test_b="def test_good(): pass\n")
        got = [x[0] for x in (run("--", "test_b.py", out="repo"), run("--rest", "--", "test_b.py", out="repo"))]
        (repo / "test_b.py").write_text("def test_good(): assert 0\n")
        seen = run("--rest", "--", "test_b.py", out="repo")
        say("where the tool writes beside the tests, its own files do not count and theirs do", (*got, seen[0]) == (0, 0, 2) and "(test_b.py)" in seen[1], (got, seen))
    dealt = chunks([f"f{i}.py::t{j}" for i in range(9) for j in range(5)] + ["new.py::never_ended"], {f"f{i}.py::t{j}": 1.0 + i for i in range(9) for j in range(5)}, 2)
    say("a test without a time is among the first", any("new.py::never_ended" in c for c in dealt[:2]), str(dealt[:2]))
    quick = chunks([f"f{i}.py::t" for i in range(9)], {f"f{i}.py::t": 0.0 for i in range(9)}, 2)
    say("no chunk is without a name, for then pytest runs the whole folder", len(quick) == 8 and all(quick), str(quick))
    split = [f for f in range(9) if sum(any(n.startswith(f"f{f}.py") for n in c) for c in dealt) > 1]
    # 234 s in 8 chunks are 29 each. Files 0 to 4 take 5 to 25 s, files 5 to 8 take 30 to 45; the two parts of one may meet in a chunk.
    say("a file stays whole, and only one that would fill more than a chunk is cut", 8 in split and min(split) >= 5, f"cut: {split}")
    print("suite self-test:", "PASS" if not bad else f"{bad} FAILED")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    for x in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX"):
        os.environ.pop(x, None)   # started from a git hook, they point every git of ours and of the tests at the hook's repository
    if argv == ["--self-test"]:
        return self_test()
    if not argv:
        print(__doc__)
        return 2
    p = argparse.ArgumentParser(description="A large pytest suite in several processes. The full text: head of this file.")
    p.add_argument("--parts", type=int, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--base", type=Path)
    p.add_argument("--write-base", type=Path)
    p.add_argument("--rest", action="store_true")
    p.add_argument("--yield", dest="give_way", type=Path)
    p.add_argument("--python", default=sys.executable)
    p.add_argument("words", nargs="+")
    a = p.parse_args(argv)
    if a.parts < 1:
        p.error("--parts: one or more")
    a.out = a.out.resolve()
    return suite(a)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
