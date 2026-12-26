#!/usr/bin/env python3
"""suite.py : a large pytest suite in several processes at once, against the failures the untouched engine has too.

  suite.py --parts 8 --out DIR [--base base.failed] [--yield QUIETFILE] [--python python3] -- tests/ [pytest options and names]
      The tests are dealt out in chunks, the slowest first by the times of the last run (DIR/times.tsv), and each process takes the
      next chunk when it is free. Every chunk's log stays in DIR.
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
    More where the names of a chunk would not fit on one command line."""
    n = max(1, min(len(tests), max(4 * parts, sum(map(len, tests)) // 250_000)))
    got: list[tuple[float, list[str]]] = [(0.0, []) for _ in range(n)]
    for t in sorted(tests, key=lambda t: -cost.get(t, 1.0)):
        i = min(range(n), key=lambda i: got[i][0])
        got[i][1].append(t)
        got[i] = (got[i][0] + cost.get(t, 1.0), got[i][1])
    return [names for _, names in sorted(got, key=lambda c: -c[0])]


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
    tests = [line for line in listing.read_text().splitlines() if "::" in line and not line.startswith(("ERROR", "FAILED"))]
    times = out / "times.tsv"
    cost = {name: float(s) for s, name in (line.split("\t") for line in times.read_text().splitlines())} if times.exists() else {}
    todo = chunks(tests, cost, a.parts)
    options = [w for w in a.words if w.startswith("-")]
    print(f"{len(tests)} tests in {len(todo)} chunks, {a.parts} at a time", flush=True)
    running: dict[subprocess.Popen[bytes], int] = {}
    codes: dict[int, int] = {}
    started = 0
    while started < len(todo) or running:
        while started < len(todo) and len(running) < a.parts:
            running[pytest(a, ["--durations=0", "-rfE", *options, *todo[started]], out / f"chunk-{started}.log")] = started
            started += 1
        if gives_way():
            for p in running:
                os.killpg(p.pid, signal.SIGTERM)
            for p in running:
                p.wait()
            print(f"{a.give_way} appeared: ended, no result")
            return 75
        for p in [p for p in running if p.poll() is not None]:
            codes[running.pop(p)] = p.returncode
        time.sleep(0.2)
    failed, spent, results, broken = set(), collections.Counter(), collections.Counter(), []
    for i, code in sorted(codes.items()):
        log = (out / f"chunk-{i}.log").read_text(errors="replace")
        for s, name in re.findall(r"^([\d.]+)s (?:call|setup|teardown)\s+(\S.*)$", log, re.M):
            spent[name] += float(s)
        failed |= {x.split(" - ")[0].strip() for x in re.findall(r"^(?:FAILED|ERROR) (.*)$", log, re.M)}
        last = log.strip().splitlines()[-1] if log.strip() else ""
        for n, word in re.findall(r"(\d+) (passed|failed|skipped|error|xfailed|xpassed)", last):
            results[word] += int(n)
        if code not in (0, 1) or not re.search(r"\d+ (passed|failed|skipped|error|xfailed|xpassed)", last):
            broken.append(f"chunk {i} ended with exit {code}: {last[:160]}")
    if spent:
        times.write_text("".join(f"{s:.2f}\t{name}\n" for name, s in spent.most_common()))
    if a.write_base:
        a.write_base.write_text("".join(f"{x}\n" for x in sorted(failed)))
    base = set(a.base.read_text().split("\n")) if a.base else set()
    new = sorted(failed - base)
    seen = sum(results.values())
    print(", ".join(f"{n} {w}" for w, n in results.most_common()) or "nothing ran")
    if seen != len(tests):
        broken.append(f"{len(tests)} tests were collected, {seen} have a result")
    for line in broken + [f"NEW FAILURE {x}" for x in new]:
        print(line)
    if known := sorted(failed & base):
        print(f"{len(known)} fail on the untouched engine too")
    return 1 if broken or (new and not a.write_base) else 0


def self_test() -> int:
    bad = 0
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
        slowest = (root / "out/times.tsv").read_text().splitlines()[0]
        good = "test_slow" in slowest
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} the times are kept, slowest first: {slowest}")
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
    p.add_argument("--yield", dest="give_way", type=Path)
    p.add_argument("--python", default=sys.executable)
    p.add_argument("words", nargs="+")
    return suite(p.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
