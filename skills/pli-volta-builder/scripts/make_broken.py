#!/usr/bin/env python3
"""make_broken.py : copies of a kernel, each with one deliberate fault. The test of the kernel must fail on every one of them.

  make_broken.py FAULTS.json OUTDIR [NAME ...]     writes, builds and tries them all, or the named ones; OUTDIR/broken.json lists them
  make_broken.py --self-test

FAULTS.json, written before the kernel is made faster; paths seen from its own folder:
  {"build": ["nvcc", "-O3", "-gencode=arch=compute_70,code=sm_70", "-I", "{dir}", "-shared", "-Xcompiler", "-fPIC", "-o", "{out}", "{src}"],
   {src} is the broken copy, {dir} the folder of the good file (for its includes), {out} the library. Without `build` only the sources are written.
   "library": "libgate.so",     the name it gets in {folder}, where nothing else lies (left out: the name of the source)
   "test": ["cards.py", "run", "--cards", "8/9", "--seconds", "60", "--", "./gate_test", "{folder}"],
   the test as it judges the good kernel: it ends with 0 when all held and with 1 when it found a wrong value (another number: "wrong": 101, as a
   test of Rust ends). Through the door it holds a card for as long as it runs, and not while the compiler works. "test_cpu" is the one for faults
   that must not reach a card. Without them it only builds.
   "faults": [
     {"name": "last-row", "file": "gate.cu", "what": "the last row of a tile is not stored", "where": "card",
      "old": "if (r < rows) store(r);", "new": "if (r + 1 < rows) store(r);"}]}

What it says of each: caught (with the words of the test), MISSED: this test cannot see that fault, NOT TRIED: the test fell over, or the door said not
now. That is no wrong value, and counts for nothing. The good kernel is tried first and must hold.

It refuses a fault whose old text is not in the file exactly once (the file has moved on, or the fault hits another place too), and a
broken build whose machine code is that of the good one (machine_code.py reads both): nothing is broken in it, or it was never built, and a test that
"catches" it catches something else. A build that no toolkit reads brings a command of its own that prints what was built: "code": ["objdump", "-d", "{out}"].
The engine's own script builds your broken forms? Then ask before each test: machine_code.py compare GOOD BROKEN --want other --only THE_PROGRAM.

where: "card" or "cpu". A fault that can form an address outside its buffers, or wait for something that never comes, is "cpu": on a
card it ends in a card error that stops everybody's work. On a card only VALUES may be wrong: no address, stride, count or alignment. Test the
others with a CPU form of the loops, in buffers of exact size.
Faults worth writing for almost every kernel: the last row, tile, group or expert left out; two neighbours swapped; the scale of
another expert; the sums added in another order; one rounding more or one less; a wait left out; what an earlier launch left behind
used again; the other half of a double buffer; one card's own part missing. And what kernels of others got past their tests with
(references/kernel-tests.md): the inputs read once and never again; right at one size only; long inputs cut to their end; the sums kept
in half precision; a NaN stored as a number. One for each program of the kernel: a fault that is missed may stand in a program the test never starts.

Exit: 0 every fault was caught; 1 one was missed, the good kernel is wrong, or a fault is not usable; 2 usage; 3 INCONCLUSIVE: one was not tried.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from machine_code import Unread, read


class Useless(Exception):
    """A broken build that would show nothing; the text says why."""


def words(command: list[str], src: Path, out: Path, home: Path) -> list[str]:
    fill = {"{src}": str(src), "{out}": str(out), "{dir}": str(home), "{folder}": str(out.parent)}
    return [re.sub("|".join(map(re.escape, fill)), lambda m: fill[m[0]], w) for w in command]


def run(command: list[str], src: Path, out: Path, home: Path) -> str:
    r = subprocess.run(words(command, src, out, home), capture_output=True, text=True)
    if r.returncode:
        raise Useless(f"{command[0]} failed on {src}: {(r.stderr or r.stdout).strip()[-600:]}")
    return r.stdout


def machine_code(d: dict, src: Path, out: Path, home: Path) -> object:
    """Builds, and gives what was built in a form that can be compared: names of files count for nothing in it."""
    if "build" not in d:
        return None
    run(d["build"], src, out, home)
    if "code" not in d:
        return {name: p.code for name, p in read(out, "sm_70").items()}
    return "\n".join(line for line in run(d["code"], src, out, home).splitlines() if src.name not in line and out.name not in line)


def make(file: Path, outdir: Path, names: list[str]) -> dict[str, dict]:
    d = json.loads(file.read_text())
    if not d["faults"]:
        raise Useless(f"{file.name} names no fault: a test that met no broken build has shown nothing")
    if len({f["name"] for f in d["faults"]} | {"good"}) != len(d["faults"]) + 1:
        raise Useless("two faults have the same name, or one is called good, as the folder of the good kernel is")
    if unknown := set(names) - {f["name"] for f in d["faults"]}:
        raise Useless(f"no fault is called {min(unknown)}")
    done: dict[str, dict] = {}
    good: dict[str, object] = {}
    for f in d["faults"]:
        if names and f["name"] not in names:
            continue
        if f["where"] not in ("card", "cpu"):
            raise Useless(f"{f['name']}: where is card or cpu, not {f['where']!r}")
        source = file.parent / f["file"]
        text = source.read_text()
        if (n := text.count(f["old"])) != 1 or f["old"] == f["new"]:
            raise Useless(f"{f['name']}: the old text stands {n} times in {source.name}, once is needed" if n != 1 else f"{f['name']}: old and new are the same")
        library = d.get("library", source.stem + ".so")
        folder = outdir / f["name"]
        folder.mkdir(parents=True, exist_ok=True)
        src, out = folder / source.name, folder / library
        src.write_text(text.replace(f["old"], f["new"]))
        code = machine_code(d, src, out, source.parent)
        if code is not None:
            if f["file"] not in good:
                plain = good_one(outdir, f["file"])
                plain.parent.mkdir(parents=True, exist_ok=True)
                plain.write_text(text)
                good[f["file"]] = machine_code(d, plain, plain.parent / library, source.parent)
            if code == good[f["file"]]:
                raise Useless(f"{f['name']}: its machine code is that of the good kernel; nothing is broken in it")
        done[f["name"]] = {"what": f["what"], "where": f["where"], "file": f["file"], "source": str(src), "library": str(out) if "build" in d else None}
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "broken.json").write_text(json.dumps(done, indent=1) + "\n")
    return done


def good_one(outdir: Path, file: str) -> Path:
    return outdir / "good" / Path(file).stem / Path(file).name


def tried(command: list[str], wrong: int) -> tuple[str, str]:
    """What a test says of a library: held, caught, or NOT TRIED; and its words. A program of Python that fell over ends with 1 too, so its last words count."""
    r = subprocess.run(command, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode == 0:
        return "held", ""
    said = [line.strip() for line in (r.stdout + "\n" + r.stderr).splitlines() if line.strip()]
    last = said[-1] if said else ""
    told = next((line for line in said if re.match(r"(FAIL|WRONG|AssertionError|assertion )", line)), last)
    fell = "Traceback (most recent call last)" in r.stderr and not any(line.startswith("AssertionError") for line in said)
    if r.returncode == wrong and not fell:
        return "caught", told
    return "NOT TRIED", f"{last}{'; ' if last else ''}it ended with {r.returncode}"


def try_all(d: dict, home: Path, outdir: Path, done: dict[str, dict]) -> int:
    """Every good library first, then every broken one."""
    tests, wrong = {"card": d.get("test"), "cpu": d.get("test_cpu")}, d.get("wrong", 1)
    verdicts = []

    def tell(verdict: str, name: str, more: str) -> None:
        verdicts.append(verdict)
        print(f"{verdict:9} {name}{': ' if more else ''}{more[:300]}", flush=True)
    for file, where in dict.fromkeys((x["file"], x["where"]) for x in done.values() if tests[x["where"]]):
        plain = good_one(outdir, file)
        verdict, more = tried(words(tests[where], plain, plain.parent / Path(next(x["library"] for x in done.values() if x["file"] == file)).name, (home / file).parent), wrong)
        tell("WRONG" if verdict == "caught" else verdict, f"the good one ({file}, {where})", more)
    if verdicts.count("held") < len(verdicts):
        print("The good kernel does not hold in its own test, so nothing was learned about the broken ones" if "WRONG" in verdicts else "INCONCLUSIVE")
        return 1 if "WRONG" in verdicts else 3
    for name, x in done.items():
        if not (test := tests[x["where"]]):
            tell("NOT TRIED", f"{name}: {x['what']}", "never on a card, and there is no `test_cpu`" if x["where"] == "cpu" else "there is no `test`")
            continue
        verdict, more = tried(words(test, Path(x["source"]), Path(x["library"]), (home / x["file"]).parent), wrong)
        tell("MISSED" if verdict == "held" else verdict, f"{name}: {x['what']}", "this test cannot see that fault" if verdict == "held" else more)
    return 1 if "MISSED" in verdicts else 3 if "NOT TRIED" in verdicts else 0


def self_test() -> int:
    bad = 0
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        (root / "k.cu").write_text("// rows\nfor r in rows: store(r)\nsum = a + b\n")
        # A stand-in for the compiler: the "machine code" is the source without its comments.
        base = {"build": ["cp", "{src}", "{out}"], "code": ["grep", "-v", "^//", "{out}"]}
        fault = {"name": "last-row", "file": "k.cu", "what": "the last row is left out", "where": "card", "old": "in rows:", "new": "in rows[:-1]:"}
        for words, change, want in (("a real fault", {}, "written"), ("the text is gone", {"old": "in lines:"}, "stands 0 times"), ("the text is there twice", {"old": "r"}, "times in k.cu, once"),
                                    ("only a comment differs", {"old": "// rows", "new": "// lines"}, "machine code is that of the good"), ("nowhere to run it", {"where": "gpu"}, "card or cpu")):
            (root / "F.json").write_text(json.dumps({**base, "faults": [{**fault, **change}]}))
            try:
                got = "written " + make(root / "F.json", root / "out", [])["last-row"]["source"]
                got = got if "rows[:-1]" in (root / "out/last-row/k.cu").read_text() and (root / "out/last-row/k.so").exists() else "not written"
            except Useless as e:
                got = str(e)
            good = want in got
            bad += not good
            print(f"{'ok  ' if good else 'FAIL'} {words}: {got[:120]}")
        (root / "F.json").write_text(json.dumps({**base, "faults": []}))
        good = main([str(root / "F.json"), str(root / "none")]) == 1 and not (root / "none").exists()
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} a list without a fault is refused, and nothing is written")
    print("make_broken self-test:", "PASS" if not bad else f"{bad} FAILED")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        return self_test()
    if len(argv) < 2 or argv[0].startswith("-"):
        print(__doc__)
        return 2
    file, outdir = Path(argv[0]).resolve(), Path(argv[1]).resolve()
    try:
        done = make(file, outdir, argv[2:])
        d = json.loads(file.read_text())
        if (d.get("test") or d.get("test_cpu")) and "build" not in d:
            raise Useless("there is a test and no `build`: nothing to try it on")
    except (Useless, Unread, OSError, KeyError, ValueError) as e:
        print(f"STOPPED: {e if not isinstance(e, KeyError) else f'the field {e} is missing'}" + (". Nobody can see whether anything was broken: give `code`" if isinstance(e, Unread) else ""))
        return 1
    if d.get("test") or d.get("test_cpu"):
        return try_all(d, file.parent, outdir, done)
    for name, x in done.items():
        print(f"{x['where']:4} {name}: {x['what']}")
    if only := [n for n, x in done.items() if x["where"] == "cpu"]:
        print(f"never on a card: {', '.join(only)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
