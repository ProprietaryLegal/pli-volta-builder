#!/usr/bin/env python3
"""make_broken.py : copies of a kernel, each with one deliberate fault. The test of the kernel must fail on every one of them.

  make_broken.py FAULTS.json OUTDIR [NAME ...]     writes (and builds) them all, or the named ones; OUTDIR/broken.json lists them
  make_broken.py --self-test

FAULTS.json, paths seen from its own folder:
  {"build": ["nvcc", "-O3", "-gencode=arch=compute_70,code=sm_70", "-I", "{dir}", "-shared", "-Xcompiler", "-fPIC", "-o", "{out}", "{src}"],
   {src} is the broken copy, {dir} the folder of the good file (for its includes), {out} the library. Without `build` only the sources are written.
   "faults": [
     {"name": "last-row", "file": "gate.cu", "what": "the last row of a tile is not stored", "where": "card",
      "old": "if (r < rows) store(r);", "new": "if (r + 1 < rows) store(r);"}]}

It refuses a fault whose old text is not in the file exactly once (the file has moved on, or the fault hits another place too), and a
broken build whose machine code is that of the good one (machine_code.py reads both): nothing is broken in it, or it was never built, and a test that
"catches" it catches something else. A build that no toolkit reads brings a command of its own that prints what was built: "code": ["objdump", "-d", "{out}"].
The engine's own script builds your broken forms? Then ask before each test: machine_code.py compare GOOD BROKEN --want other --only THE_PROGRAM.

where: "card" or "cpu". A fault that can form an address outside its buffers, or wait for something that never comes, is "cpu": on a
card it ends in a card error that stops everybody's work. Test those with a CPU form of the loops, in buffers of exact size.
Faults worth writing for almost every kernel: the last row, tile, group or expert left out; two neighbours swapped; the scale of
another expert; the sums added in another order; one rounding more or one less; a wait left out; what an earlier launch left behind
used again; the other half of a double buffer; one card's own part missing. And what kernels of others got past their tests with
(references/kernel-tests.md): the inputs read once and never again; right at one size only; long inputs cut to their end; the sums kept
in half precision; a NaN stored as a number.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from machine_code import Unread, read


class Useless(Exception):
    """A broken build that would show nothing; the text says why."""


def run(command: list[str], src: Path, out: Path, home: Path) -> str:
    r = subprocess.run([w.replace("{src}", str(src)).replace("{out}", str(out)).replace("{dir}", str(home)) for w in command], capture_output=True, text=True)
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
    if len({f["name"] for f in d["faults"]}) != len(d["faults"]):
        raise Useless("two faults have the same name")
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
        folder = outdir / f["name"]
        folder.mkdir(parents=True, exist_ok=True)
        src, out = folder / source.name, folder / (source.stem + ".so")
        src.write_text(text.replace(f["old"], f["new"]))
        code = machine_code(d, src, out, source.parent)
        if code is not None:
            if f["file"] not in good:
                (outdir / "good").mkdir(exist_ok=True)
                plain = outdir / "good" / source.name
                plain.write_text(text)
                good[f["file"]] = machine_code(d, plain, outdir / "good" / (source.stem + ".so"), source.parent)
            if code == good[f["file"]]:
                raise Useless(f"{f['name']}: its machine code is that of the good kernel; nothing is broken in it")
        done[f["name"]] = {"what": f["what"], "where": f["where"], "source": str(src), "library": str(out) if "build" in d else None}
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "broken.json").write_text(json.dumps(done, indent=1) + "\n")
    return done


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
    try:
        done = make(Path(argv[0]).resolve(), Path(argv[1]).resolve(), argv[2:])
    except (Useless, Unread, OSError, KeyError, ValueError) as e:
        print(f"STOPPED: {e if not isinstance(e, KeyError) else f'the field {e} is missing'}" + (". Nobody can see whether anything was broken: give `code`" if isinstance(e, Unread) else ""))
        return 1
    for name, x in done.items():
        print(f"{x['where']:4} {name}: {x['what']}")
    if only := [n for n, x in done.items() if x["where"] == "cpu"]:
        print(f"never on a card: {', '.join(only)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
