#!/usr/bin/env python3
"""suite.py : a large pytest suite in several processes at once, against the failures the untouched engine has too.

  suite.py --parts 8 --out DIR [--base base.failed] [--rest] [--yield QUIETFILE] [--python python3] -- tests/ [pytest options and names]
      The tests are dealt out in chunks, the slowest first by the times of the last run (DIR/times.tsv), and each process takes the
      next chunk when it is free. A file stays whole, for what it prepares is prepared once; only a long one is cut. A test without a
      time counts as the slowest there is, and goes first: it is often one that never came to its end. Every chunk's log stays in DIR.
      --rest   goes on after a suite that was ended: what has passed at this very commit (DIR/passed.txt) is not run again.
      --base   names of tests that fail on the untouched engine, one a line. Only a failure that is not among them counts.
               `suite.py ... --write-base base.failed` on the untouched engine writes the file.
      --yield  the suite ends itself (exit 75, no result) as soon as this file exists: the state folder's QUIET, so that a timed run
               on the cards does not share the processors with it.
  suite.py --self-test                    (needs pytest)

Exit: 0 nothing new fails, 1 something new fails or a chunk could not run, 75 it gave way, 2 usage.
One thread a process (OMP_NUM_THREADS=1): tests that start many threads each make a machine slower, not faster.
"""
from __future__ import annotations

import argparse
import collections
import itertools
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def pytest(a: argparse.Namespace, words: list[str], log: Path) -> subprocess.Popen[bytes]:
    env = {**os.environ, "OMP_NUM_THREADS": "1", "CUDA_VISIBLE_DEVICES": "", "PYTHONDONTWRITEBYTECODE": "1"}
    with log.open("wb") as f:
        return subprocess.Popen([a.python, "-m", "pytest", "-q", "-p", "no:cacheprovider", *words], stdout=f, stderr=subprocess.STDOUT, env=env, start_new_session=True)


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
        i = min(range(n), key=lambda i: got[i][0])
        got[i] = (got[i][0] + seconds, got[i][1] + piece)
    return [names for _, names in sorted(got, key=lambda c: (any(t not in cost for t in c[1]), c[0]), reverse=True)]


def tree(words: list[str]) -> str:
    """The commit in which the tests lie, with a + when a file of it was changed since; empty where that cannot be told."""
    found = set()
    for p in [p for w in words if not w.startswith("-") and (p := Path(w.split("::")[0])).exists()] or [Path()]:
        git = lambda *x: subprocess.run(["git", "-C", str(p if p.is_dir() else p.parent), *x], capture_output=True, text=True).stdout.strip()
        head = git("rev-parse", "HEAD")
        found.add(head + ("+" if git("status", "--porcelain", "--untracked-files=no") else ""))
    return "" if "" in found else " ".join(sorted(found))


def suite(a: argparse.Namespace) -> int:
    out: Path = a.out
    out.mkdir(parents=True, exist_ok=True)
    gives_way = lambda: a.give_way is not None and a.give_way.exists()
    if gives_way():
        print(f"{a.give_way} is there: not started")
        return 75
    listing = out / "collect.log"
    if pytest(a, ["--collect-only", *a.words], listing).wait() != 0:
        print(f"the tests cannot be collected; the end of {listing}:\n" + "\n".join(listing.read_text(errors="replace").splitlines()[-15:]))
        return 1
    every = [line for line in listing.read_text().splitlines() if "::" in line and not line.startswith(("ERROR", "FAILED"))]
    passed, now, before = out / "passed.txt", tree(a.words), set()
    if a.rest:
        at, *names = passed.read_text().split("\n") if passed.exists() else ["no commit"]
        if at != now or "+" in now:
            print(f"what had passed belongs to {at or 'a folder without git'}, these files are {now or 'not in git'} (+ is changed since): run all of it, without --rest")
            return 2
        before = set(names)
        if not now:
            print("no git here: nobody can tell whether the files are those of the last run")
    else:
        passed.write_text(f"{now}\n")
    tests = [t for t in every if t not in before]
    times = out / "times.tsv"
    cost = {name: float(s) for s, name in (line.split("\t") for line in times.read_text().splitlines())} if times.exists() else {}
    todo = chunks(tests, cost, a.parts) if tests else []
    options = [w for w in a.words if w.startswith("-")]
    print(f"{len(tests)} tests in {len(todo)} chunks, {a.parts} at a time", flush=True)
    running: dict[subprocess.Popen[bytes], int] = {}
    codes: dict[int, int] = {}
    started = 0
    while started < len(todo) or running:
        while started < len(todo) and len(running) < a.parts:
            running[pytest(a, [*options, "--durations=0", "-rfEp", *todo[started]], out / f"chunk-{started}.log")] = started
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
            codes[i] = p.returncode
            with passed.open("a") as f:
                f.writelines(f"{x}\n" for x in re.findall(r"^PASSED (\S.*)$", (out / f"chunk-{i}.log").read_text(errors="replace"), re.M))
        time.sleep(0.2)
    failed, spent, results, broken = set(), collections.Counter(), collections.Counter(), []
    for i, code in sorted(codes.items()):
        log = (out / f"chunk-{i}.log").read_text(errors="replace")
        for s, name in re.findall(r"^([\d.]+)s (?:call|setup|teardown)\s+(\S.*)$", log, re.M):
            spent[name] += float(s)
        named = {x.split(" - ")[0].strip() for x in re.findall(r"^(?:FAILED|ERROR) (.*)$", log, re.M)}
        failed |= named
        last = log.strip().splitlines()[-1] if log.strip() else ""
        for n, word in re.findall(r"(\d+) (passed|failed|skipped|error|xfailed|xpassed)", last):
            results[word] += int(n)
        if code not in (0, 1) or not re.search(r"\d+ (passed|failed|skipped|error|xfailed|xpassed)", last):
            broken.append(f"chunk {i} ended with exit {code}: {last[:160]}")
        else:
            spent.update(dict.fromkeys(todo[i], 0.0))   # all of them came to an end; pytest does not list a time under 5 ms
            if code == 1 and not named:
                broken.append(f"chunk {i} has failures and does not name them: {last[:160]}")
    if spent:
        cost |= spent
        times.write_text("".join(f"{cost[t]:.2f}\t{t}\n" for t in sorted((t for t in every if t in cost), key=lambda t: -cost[t])))
    if a.write_base:
        a.write_base.write_text("".join(f"{x}\n" for x in sorted(failed)))
    base = set(a.base.read_text().split("\n")) if a.base else set()
    new = sorted(failed - base)
    seen = sum(results.values())
    print((", ".join(f"{n} {w}" for w, n in results.most_common()) or "nothing ran") + (f"; {len(every) - len(tests)} had passed before" if a.rest else ""))
    if seen != len(tests):
        broken.append(f"{len(tests)} tests were collected, {seen} have a result")
    for line in broken + [f"NEW FAILURE {x}" for x in new]:
        print(line)
    if known := sorted(failed & base):
        print(f"{len(known)} fail on the untouched engine too")
    return 1 if broken or (new and not a.write_base) else 0


def self_test() -> int:
    bad = 0

    def say(words: str, good: bool, seen: str) -> None:
        nonlocal bad
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} {words}" + ("" if good else f"\n{seen}"))

    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        (root / "test_a.py").write_text("import time\ndef test_good(): pass\ndef test_old(): assert 0\ndef test_new(): assert 0\ndef test_slow(): time.sleep(0.3)\n")
        (root / "test_dies.py").write_text("import os\ndef test_dies(): os._exit(9)\n")
        (root / "QUIET").write_text("")
        for words, extra, code, want in (("a new failure among known ones", ["--base", "base", "--", "test_a.py"], 1, "NEW FAILURE test_a.py::test_new"),
                                         ("nothing new without it", ["--base", "base", "--", "test_a.py", "--deselect=test_a.py::test_new"], 0, "1 fail on the untouched engine too"),
                                         ("a process that dies is no pass", ["--", "test_dies.py"], 1, "1 tests were collected, 0 have a result"),
                                         ("it gives way", ["--yield", "QUIET", "--", "test_a.py"], 75, "not started")):
            (root / "base").write_text("test_a.py::test_old\n")
            r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--parts", "2", "--out", "out", "--python", sys.executable, *extra], capture_output=True, text=True, cwd=root)
            good = r.returncode == code and want in r.stdout
            bad += not good
            print(f"{'ok  ' if good else 'FAIL'} {words}: exit {r.returncode}" + ("" if good else f"\n{r.stdout}{r.stderr}"))
        kept = (root / "out/times.tsv").read_text()
        say("the times are kept, slowest first, the quickest too, and none for one that did not end", "test_slow" in kept.splitlines()[0] and "::test_good" in kept and "test_dies" not in kept, kept)

        def again(*more: str, at: str = "repo") -> tuple[int, str]:
            r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--parts", "2", "--out", str(root / "o2"), "--python", sys.executable, *more], capture_output=True, text=True, cwd=root / at)
            return r.returncode, r.stdout + r.stderr

        def commit(words: str) -> None:
            for w in (["add", "test_b.py"], ["-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-q", "--allow-empty", "-m", words]):
                subprocess.run(["git", *w], cwd=root / "repo", check=True)

        (root / "repo").mkdir()
        subprocess.run(["git", "init", "-q", "."], cwd=root / "repo", check=True)
        (root / "repo/test_b.py").write_text("from pathlib import Path\ndef test_good(): pass\ndef test_later(): assert Path('../ready').exists()\n")
        commit("one")
        first = again("--", "test_b.py")
        (root / "ready").write_text("")
        rest = again("--rest", "--", "test_b.py")
        say("--rest runs what has not passed, and that alone", (first[0], rest[0]) == (1, 0) and "1 passed; 1 had passed before" in rest[1], rest[1])
        kept = (root / "o2/times.tsv").read_text()
        say("the times of the others stay", "::test_good" in kept and "::test_later" in kept, kept)
        (root / "repo/test_b.py").write_text("def test_good(): assert 0\n")
        say("a changed file takes the old passes away", again("--rest", "--", "test_b.py")[0] == 2, "")
        commit("two")
        other = again("--rest", "--", "test_b.py")
        say("so does another commit", other[0] == 2 and "without --rest" in other[1], other[1])
        subprocess.run(["git", "init", "-q", "."], cwd=root, check=True)   # a campaign folder with a history of its own around the engine's
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-q", "--allow-empty", "-m", "campaign"], cwd=root, check=True)
        again("--", "repo/test_b.py", at=".")
        commit("three")
        outside = again("--rest", "--", "repo/test_b.py", at=".")
        say("the commit is that of the tests, not of the folder it is started in", outside[0] == 2, outside[1])
        for option in ("-rs", "--no-summary"):
            hidden = again("--", "test_b.py", option)
            say(f"no failure is lost with {option}", hidden[0] == 1, hidden[1])
    dealt = chunks([f"f{i}.py::t{j}" for i in range(9) for j in range(5)] + ["new.py::never_ended"], {f"f{i}.py::t{j}": 1.0 + i for i in range(9) for j in range(5)}, 2)
    say("a test without a time is among the first", any("new.py::never_ended" in c for c in dealt[:2]), str(dealt[:2]))
    split = [f for f in range(9) if sum(any(n.startswith(f"f{f}.py") for n in c) for c in dealt) > 1]
    say("files stay whole", split == [5, 6, 7, 8], f"cut: {split}")   # 234 s in 8 chunks; files 0 to 4 take 5 to 25 s, files 5 to 8 take 30 to 45
    print("suite self-test:", "PASS" if not bad else f"{bad} FAILED")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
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
    return suite(p.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
