#!/usr/bin/env python3
"""kernel_judge.py CASES.json (--bitwise | --rtol R --atol-rms A) [--dtype f16|f32|f64|i32|u32|i64] [--final]
   kernel_judge.py freeze CASES.json (--bitwise | --rtol R --atol-rms A) [--dtype ...]

Judges the raw output of a new kernel, and first judges the test itself: a case that a broken kernel also passes
shows nothing. Run it on the processors over dumped buffers, before any server window.

CASES.json is a list, paths relative to it, each file the output buffer as raw little-endian numbers:
  {"case":      "6 rows, layer 21, real routes",
   "reference": "c1.ref.bin",            computed in a separate process, from the same packed weights
   "candidate": "c1.new.bin",
   "repeats":   ["c1.r2.bin", ...],      the same input again (aim for 20, some under load)
   "mutants":   {"last row dropped": "c1.m1.bin", ...},   the kernel broken on purpose, one way each
and where it applies:
   "inputs":    "real",                  captured from the running model; "drawn": random; "special": NaN or infinity among them
   "after":     "6 rows, layer 20",      ran in that case's buffers: its inputs overwritten, the same recorded graph again
   "unseen":    true,                    inputs that the writer of the kernel never had: a new seed, a capture held back
   "width":     4096,                    values in a row: a fault is then named by its row and column
   "dtype":     "i32"}                   where this output is of another type; whole numbers are always compared exactly

An element is wrong when |new - ref| > A * rms(reference) + R * |ref|, or when one of the two is NaN or infinite and the
other is not the same. The absolute part is scaled by the case's own output, because a fixed one passes all zeros when
the output is small.

  FAIL          a candidate has a wrong element or the wrong size, or a repeat is not bit-identical to it. A wrong answer
                that is right for another case is called so: the inputs were not read again
  INCONCLUSIVE  no mutants were given; a mutant passed every case it was run on (this test cannot see that fault), or its
                output has another size than the reference (it did not run); no repeats; one file in two parts of a case;
                a reference is empty, all zero, or not finite in a case that is not "special"; an "after" whose two
                answers are the same (a kept answer would pass); no case, or a file that cannot be read. Never a pass.
  PASS          every candidate holds, every repeat is identical, every mutant was caught at least once

--final, before a delivery: INCONCLUSIVE too without a case of real inputs, one that ran after another, and one unseen.
freeze writes CASES.frozen.json beside the list, before the kernel is written: the rule, the fingerprint of every
reference and mutant, and what the list says of each case. From then on the rule stands there, and a changed reference, a
changed word or a missing case is INCONCLUSIVE; cases and mutants may be added. It is against slips and quiet edits, not
against somebody who wants to cheat.

It prints, per case, the largest absolute and relative error, the norm ratio (a wrong scale moves it and leaves cosine at
1.0) and the first wrong element. How to choose the cases: references/kernel-tests.md. The rule comes from KernelBench
(Elliot Arledge), where 11 of 40 passing kernels failed once a case could see their attention.

Exit: 0 PASS, 1 FAIL, 3 INCONCLUSIVE, 2 usage. `--self-test` runs hand-worked cases.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import struct
import sys
import tempfile
import time
from array import array
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CODE = {"f16": "e", "f32": "f", "f64": "d", "i32": "i", "u32": "I", "i64": "q"}
WHOLE = {"i32", "u32", "i64"}
FIELDS = {"case", "reference", "candidate", "repeats", "mutants", "inputs", "after", "unseen", "width", "dtype"}
Rule = tuple[float, float] | None              # None: bitwise; else (rtol, atol in parts of the reference's rms)
Buffer = tuple[bytes, Sequence[float]]


@dataclass(frozen=True)
class Case:
    name: str
    reference: str
    candidate: str
    repeats: tuple[str, ...]
    mutants: dict[str, str]
    inputs: str      # real, drawn, special; "" where the list does not say
    after: str       # the case in whose buffers this one ran; "" for buffers of its own
    unseen: bool
    width: int       # 0: not known
    dtype: str


def parse(c: Any, number: int, dtype: str) -> Case:
    """A row of the list, or ValueError / KeyError with what is wrong in it."""
    if not isinstance(c, dict):
        raise ValueError("not an object with fields")
    if extra := sorted(set(c) - FIELDS):
        raise ValueError(f"'{extra[0]}' is not a field (known: {', '.join(sorted(FIELDS))})")
    x = Case(c.get("case", f"case {number}"), c["reference"], c["candidate"], tuple(c.get("repeats", [])), dict(c.get("mutants", {})),
             c.get("inputs", ""), c.get("after", ""), c.get("unseen", False), c.get("width", 0), c.get("dtype", dtype))
    if x.inputs not in ("", "real", "drawn", "special"):
        raise ValueError(f"inputs is {x.inputs!r}: real, drawn or special")
    if x.dtype not in CODE or type(x.unseen) is not bool or type(x.width) is not int or x.width < 0:
        raise ValueError(f"dtype, unseen or width is out of reason: {x.dtype!r}, {x.unseen!r}, {x.width!r}")
    return x


def numbers(raw: bytes, dtype: str) -> Sequence[float]:
    n, rest = divmod(len(raw), struct.calcsize(CODE[dtype]))
    if rest:
        raise ValueError(f"{len(raw)} bytes is not a whole number of {dtype} values")
    return struct.unpack(f"<{n}e", raw) if dtype == "f16" else array(CODE[dtype], raw)   # array knows no half; it keeps a prompt's millions small


def kind(x: float) -> str:
    return "number" if math.isfinite(x) else "NaN" if x != x else "+Inf" if x > 0 else "-Inf"


def errors(ref: Buffer, new: Buffer, tol: Rule, width: int = 0) -> tuple[int, str]:
    """(wrong count, text) of one output against its reference."""
    r, c = ref[1], new[1]
    if len(new[0]) != len(ref[0]):
        return max(1, len(r)), f"size {len(c)} values, reference {len(r)}"
    if new[0] == ref[0]:
        return 0, f"0 of {len(r)} wrong, every bit the same"
    finite = [x for x in r if math.isfinite(x)]
    rms = math.sqrt(math.fsum(x * x for x in finite) / max(1, len(finite)))
    size = len(ref[0]) // len(r)

    def wrong_at(i: int) -> bool:
        if kind(r[i]) != kind(c[i]):
            return True
        if not math.isfinite(r[i]):
            return False             # NaN is NaN, whatever its bits
        return ref[0][i * size:(i + 1) * size] != new[0][i * size:(i + 1) * size] if tol is None else not abs(c[i] - r[i]) <= tol[1] * rms + tol[0] * abs(r[i])

    def place(i: int) -> str:
        return f"first at row {i // width}, column {i % width}" if width else f"first at {i}"

    wrong = [i for i in range(len(r)) if wrong_at(i)]
    if odd := [i for i in wrong if kind(r[i]) != kind(c[i])]:
        pairs = Counter((kind(c[i]), "a number" if math.isfinite(r[i]) else kind(r[i])) for i in odd)
        return len(wrong), f"{len(wrong)} of {len(r)} wrong: {', '.join(f'{n} {got} where the reference has {want}' for (got, want), n in pairs.items())}; {place(odd[0])}"
    both = [(a, b) for a, b in zip(c, r) if math.isfinite(b)]
    abs_err = max((abs(a - b) for a, b in both), default=0.0)
    rel_err = max((abs(a - b) / abs(b) for a, b in both if b), default=0.0)
    ratio = math.sqrt(math.fsum(a * a for a, _ in both) / max(1, len(both))) / rms if rms else 1.0
    first = f", {place(wrong[0])}: {c[wrong[0]]:.6g} for {r[wrong[0]]:.6g}" if wrong else ""
    return len(wrong), (f"{len(wrong)} of {len(r)} wrong{first}; max abs {abs_err:.3g} ({abs_err / rms if rms else 0:.2g} of rms), "
                        f"max rel {rel_err:.3g}, norm ratio {ratio:.6f}")


def judge(rows: Any, tol: Rule, dtype: str, read: Callable[[str], bytes], final: bool = False, doubts: tuple[str, ...] = ()) -> tuple[str, list[str]]:
    """(verdict, lines). read(path) gives the bytes of one buffer; doubts are what the frozen list says already."""
    lines: list[str] = []
    fails: list[str] = []
    unsure = list(doubts)
    caught: dict[str, list[str]] = {}
    tried: set[str] = set()
    if not isinstance(rows, list) or not rows:
        return "INCONCLUSIVE", ["no cases"]
    cases: dict[str, Case] = {}
    for i, c in enumerate(rows, 1):
        name = c.get("case", f"case {i}") if isinstance(c, dict) else f"case {i}"
        try:
            if name in cases:
                raise ValueError("two cases have this name")
            cases[name] = parse(c, i, dtype)
        except (ValueError, KeyError, TypeError) as e:
            unsure.append(f"{name}: cannot be read: {type(e).__name__} {e}")

    def load(path: str, c: Case) -> Buffer:
        raw = read(path)
        return raw, numbers(raw, c.dtype)

    def rule(c: Case) -> Rule:
        return None if c.dtype in WHOLE else tol

    def kept(c: Case, new: Buffer) -> str:
        """A wrong answer that is right for another case."""
        for o in cases.values():
            try:
                if o.name != c.name and o.dtype == c.dtype and not errors(load(o.reference, o), new, rule(o))[0]:
                    return f". It is the answer of '{o.name}': the inputs were not read again, or an old result was given back"
            except (OSError, ValueError, ZeroDivisionError):
                continue    # that case says so itself
        return ""

    def one(c: Case) -> None:
        parts = {"reference": c.reference, "candidate": c.candidate} | {f"repeat {i}": p for i, p in enumerate(c.repeats, 1)} | {f"mutant '{m}'": p for m, p in c.mutants.items()}
        first: dict[str, str] = {}
        for part, path in parts.items():
            if (other := first.setdefault(os.path.normpath(path), part)) != part:
                unsure.append(f"{c.name}: {other} and {part} are the same file, {path}: held against itself it shows nothing")
        ref = load(c.reference, c)
        finite = [x for x in ref[1] if math.isfinite(x)]
        if not ref[1] or (finite and not any(finite)) or (len(finite) < len(ref[1]) and c.inputs != "special"):
            unsure.append(f"{c.name}: the reference is empty, all zero or not finite")
            return
        new = load(c.candidate, c)
        wrong, text = errors(ref, new, rule(c), c.width)
        if wrong:
            fails.append(c.name)
        lines.append(f"{'FAIL' if wrong else 'ok  '} {c.name}: {text}" + (kept(c, new) if wrong else ""))
        if c.after:
            if c.after not in cases:
                raise ValueError(f"no case is called '{c.after}'")
            before = cases[c.after]
            if not errors(ref, load(before.reference, before), rule(c))[0]:
                unsure.append(f"{c.name}: an answer kept from '{c.after}' would pass here: the two are the same within the rule. Take inputs that lie apart")
        differ = sum(read(p) != new[0] for p in c.repeats)
        if differ:
            fails.append(c.name)
            lines.append(f"FAIL {c.name}: {differ} of {len(c.repeats)} repeats of the same input gave other bits")
        if not c.repeats:
            unsure.append(f"{c.name}: no repeats, so nothing shows it gives the same answer twice")
        for m, path in c.mutants.items():
            broken = load(path, c)
            if len(broken[0]) != len(ref[0]):
                unsure.append(f"{c.name}: mutant '{m}' gave {len(broken[1])} values where the reference has {len(ref[1])}: it did not run to its end, and that is no fault this test has seen")
                continue
            tried.add(m)
            if errors(ref, broken, rule(c))[0]:
                caught.setdefault(m, []).append(c.name)

    for c in cases.values():
        try:
            one(c)
        except (OSError, ValueError, TypeError) as e:
            unsure.append(f"{c.name}: cannot be read: {type(e).__name__} {e}")
    for m in sorted(tried):
        lines.append(f"mutant '{m}': " + (f"caught by {len(caught[m])} case(s)" if m in caught else "PASSED EVERY CASE"))
        if m not in caught:
            unsure.append(f"mutant '{m}' passes: this test cannot see that fault")
    if not tried:
        unsure.append("no mutants that ran: nothing shows this test can fail")
    seen = {"no case has real inputs": sum(c.inputs == "real" for c in cases.values()),
            "no case ran after another in the same buffers": sum(bool(c.after) for c in cases.values()),
            "no case is unseen": sum(c.unseen for c in cases.values())}
    real, after, unseen = seen.values()
    lines.append(f"{len(cases)} cases: {real} with real inputs, {after} after another in the same buffers, {unseen} unseen")
    if missing := [words for words, n in seen.items() if not n]:
        if final:
            unsure += [f"{words}, and a delivery needs one" for words in missing]
        else:
            lines.append(f"not looked at: {'; '.join(missing)} (--final asks for them)")
    lines += [f"unsure: {u}" for u in unsure]
    verdict = "FAIL" if fails else ("INCONCLUSIVE" if unsure else "PASS")
    return verdict, lines + [f"KERNEL {verdict}"]


def fingerprint(rows: Any, dtype: str, read: Callable[[str], bytes]) -> dict[str, dict[str, Any]]:
    """For each case what must not change: what its files hold, each by the part it plays, and what the list says of the case.
    What the new kernel wrote is not among them, and neither is the width, which only gives a fault its row and column."""
    out: dict[str, dict[str, Any]] = {}
    for i, row in enumerate(rows, 1):
        c = parse(row, i, dtype)
        if c.name in out:
            raise ValueError(f"two cases are called '{c.name}'")
        files = {"reference": c.reference} | {f"mutant '{m}'": p for m, p in c.mutants.items()}
        out[c.name] = {"dtype": c.dtype, "inputs": c.inputs, "after": c.after, "unseen": c.unseen} | {part: hashlib.sha256(read(p)).hexdigest() for part, p in files.items()}
    if not out:
        raise ValueError("no cases")
    return out


def changed(frozen: dict[str, dict[str, Any]], now: dict[str, dict[str, Any]]) -> list[str]:
    out = [f"'{name}' is gone" for name in frozen if name not in now]
    for name, marks in frozen.items():
        out += [f"'{name}': its {part} has changed or is gone" for part, mark in marks.items() if name in now and now[name].get(part) != mark]
    return out


def self_test() -> int:
    def f32(*v: float) -> bytes:
        return struct.pack(f"<{len(v)}f", *v)
    # Reference 3, 4, 0, 0: rms = sqrt(25 / 4) = 2.5. With rtol 0 and atol 0.01 of rms the limit is 0.025.
    ref, near, far = f32(3, 4, 0, 0), f32(3, 4.0155, 0, 0), f32(3, 4.03125, 0, 0)
    # A small output, rms 0.0125. All zeros is wrong by 0.0125 a value: inside a fixed 0.05, far outside 0.01 * rms.
    small, zeros = f32(.0125, -.0125), f32(0, 0)
    loose = (0.0, 4.0)     # 4 * 0.0125 = 0.05, the fixed limit that let an all-zeros kernel pass on KernelBench
    ok, bad = (0.0, 0.01), 0

    def check(name: str, want: str, tol: Rule, has: str, **case: Any) -> None:
        nonlocal bad
        disk: dict[str, bytes] = {}

        def put(path: str, raw: bytes) -> str:
            disk[path] = raw
            return path
        row = {part: put(part, x) if part in ("reference", "candidate") else [put(f"repeat {i}", raw) for i, raw in enumerate(x)] if part == "repeats"
               else {m: put(f"mutant {m}", raw) for m, raw in x.items()} for part, x in case.items()}
        got, lines = judge([{"case": "c", **row}] if case else [], tol, "f32", disk.__getitem__)
        good = got == want and any(has in x for x in lines)
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} {name}: want {want} with '{has}', got {got}: {' | '.join(lines)}")
    m = {"half scale": f32(1.5, 2, 0, 0)}   # norm ratio 0.5, cosine exactly 1
    check("holds", "PASS", ok, "0 of 4 wrong", reference=ref, candidate=near, repeats=[near], mutants=m)
    check("over the limit", "FAIL", ok, "1 of 4 wrong, first at 1", reference=ref, candidate=far, repeats=[far], mutants=m)
    check("near is not bitwise", "FAIL", None, "1 of 4 wrong", reference=ref, candidate=near, repeats=[near], mutants=m)
    check("bitwise", "PASS", None, "caught by 1", reference=ref, candidate=ref, repeats=[ref, ref], mutants=m)
    check("wrong scale", "FAIL", ok, "norm ratio 0.500000", reference=ref, candidate=m["half scale"], repeats=[m["half scale"]], mutants=m)
    check("not repeatable", "FAIL", ok, "1 of 2 repeats", reference=ref, candidate=ref, repeats=[ref, near], mutants=m)
    check("zeros pass a loose test", "INCONCLUSIVE", loose, "PASSED EVERY CASE", reference=small, candidate=small, repeats=[small], mutants={"zeros": zeros})
    check("zeros caught when scaled", "PASS", ok, "caught by 1", reference=small, candidate=small, repeats=[small], mutants={"zeros": zeros})
    check("no mutants", "INCONCLUSIVE", ok, "no mutants", reference=ref, candidate=ref, repeats=[ref])
    check("no repeats", "INCONCLUSIVE", ok, "no repeats", reference=ref, candidate=ref, mutants=m)
    check("NaN", "FAIL", ok, "1 NaN where the reference has a number; first at 3", reference=ref, candidate=f32(3, 4, 0, math.nan), repeats=[], mutants=m)
    check("short output", "FAIL", ok, "size 3 values", reference=ref, candidate=f32(3, 4, 0), repeats=[], mutants=m)
    check("dead reference", "INCONCLUSIVE", ok, "all zero", reference=zeros, candidate=zeros, repeats=[zeros], mutants={"x": ref})
    check("a mutant that wrote nothing", "INCONCLUSIVE", ok, "gave 0 values where the reference has 4", reference=ref, candidate=ref, repeats=[ref], mutants={"half scale": b""})
    check("no cases", "INCONCLUSIVE", ok, "no cases")
    check("a case without its reference", "INCONCLUSIVE", ok, "cannot be read: KeyError 'reference'", candidate=ref, repeats=[ref], mutants=m)
    check("a candidate cut in a number", "INCONCLUSIVE", ok, "not a whole number", reference=ref, candidate=ref[:-1], repeats=[ref], mutants=m)
    with tempfile.TemporaryDirectory() as d:
        for name, text, want in (("a buffer that is not there", json.dumps([{"case": "c", "reference": "gone.bin"}]), 3), ("half a list", '[{"case": ', 3), ("no list", '{"case": "c"}', 3)):
            with open(os.path.join(d, "cases.json"), "w") as f:
                f.write(text)
            got = main([os.path.join(d, "cases.json"), "--bitwise"])
            bad += got != want
            print(f"{'ok  ' if got == want else 'FAIL'} {name}: exit {got}, want {want}")
    print("kernel_judge self-test:", "PASS" if not bad else f"{bad} FAILED")
    return 1 if bad else 0


def in_words(rule: Rule, dtype: str) -> str:
    return f"{'bitwise' if rule is None else f'rtol {rule[0]}, atol {rule[1]} of rms'}, {dtype}"


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        return self_test()
    if not argv:
        print(__doc__)
        return 2
    freeze = argv[0] == "freeze"
    p = argparse.ArgumentParser()
    p.add_argument("cases", type=Path)
    p.add_argument("--bitwise", action="store_true")
    p.add_argument("--rtol", type=float)
    p.add_argument("--atol-rms", type=float)
    p.add_argument("--dtype", choices=sorted(CODE))
    p.add_argument("--final", action="store_true")
    a = p.parse_args(argv[freeze:])
    folder: Path = a.cases.parent
    frozen_file: Path = a.cases.with_suffix(".frozen.json")
    given = a.bitwise or a.rtol is not None or a.atol_rms is not None
    if (a.rtol is None) != (a.atol_rms is None) or (a.bitwise and a.rtol is not None) or not (given or (frozen_file.exists() and not freeze)):
        p.error("say --bitwise, or both --rtol and --atol-rms (written in the plan before the data)")

    def read(path: str) -> bytes:
        return (folder / path).read_bytes()

    rule: Rule = None if a.bitwise or not given else (a.rtol, a.atol_rms)
    dtype: str = a.dtype or "f32"
    doubts: list[str] = []
    since = ""
    try:
        cases = json.loads(a.cases.read_text())
        if freeze:
            if frozen_file.exists():
                print(f"NOT FROZEN: {a.cases.name} is frozen already ({frozen_file}). Another rule is another test: take that file away by hand, and say why where the rule stands")
                return 3
            marks = fingerprint(cases, dtype, read)
            frozen_file.write_text(json.dumps({"frozen": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "rule": rule, "dtype": dtype, "cases": marks}, indent=1) + "\n")
            print(f"FROZEN: {len(marks)} cases, {in_words(rule, dtype)}, in {frozen_file.name}")
            return 0
        if frozen_file.exists():
            f = json.loads(frozen_file.read_text())
            theirs: Rule = None if f["rule"] is None else (f["rule"][0], f["rule"][1])
            if (given and rule != theirs) or (a.dtype and a.dtype != f["dtype"]):
                print(f"KERNEL INCONCLUSIVE: another rule ({in_words(rule, a.dtype or f['dtype'])}) than the one that was frozen on {f['frozen']} ({in_words(theirs, f['dtype'])})")
                return 3
            rule, dtype, since = theirs, f["dtype"], f", frozen on {f['frozen']}"
            doubts = changed(f["cases"], fingerprint(cases, dtype, read))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print(f"{'NOT FROZEN' if freeze else 'KERNEL INCONCLUSIVE'}: the cases cannot be read: {type(e).__name__} {e}")
        return 3
    print(f"applied: {in_words(rule, dtype)}{since}")
    verdict, lines = judge(cases, rule, dtype, read, a.final, tuple(doubts))
    print("\n".join(lines))
    return {"PASS": 0, "FAIL": 1, "INCONCLUSIVE": 3}[verdict]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
