#!/usr/bin/env python3
"""kernel_judge.py CASES.json (--bitwise | --rtol R --atol-rms A) [--dtype f16|f32|f64]

Judges the raw output of a new kernel, and first judges the test itself: a case that a broken kernel also passes
shows nothing. Run it on CPU over dumped buffers, before any server window.

CASES.json is a list, paths relative to it, each file the output buffer as raw little-endian numbers:
  {"case":      "6 rows, layer 21, real routes",
   "reference": "c1.ref.bin",            computed in a separate process, from the same packed weights
   "candidate": "c1.new.bin",
   "repeats":   ["c1.r2.bin", ...],      the same input again (aim for 20, some under load)
   "mutants":   {"last row dropped": "c1.m1.bin", ...}}   the kernel broken on purpose, one way each

An element is wrong when |new - ref| > A * rms(reference) + R * |ref|, or when it is NaN or infinite. The absolute part
is scaled by the case's own output, because a fixed one passes all zeros when the output is small.

  FAIL          a candidate has a wrong element or the wrong size, or a repeat is not bit-identical to it
  INCONCLUSIVE  no mutants were given; a mutant passed every case it was run on (this test cannot see that fault);
                no repeats; a reference is empty, all zero or not finite; no case, or a file that cannot be read. Never a pass.
  PASS          every candidate holds, every repeat is identical, every mutant was caught at least once

It prints, per case, the largest absolute and relative error, the norm ratio (a wrong scale moves it and leaves cosine at
1.0) and the first wrong element. The rule comes from KernelBench (Elliot Arledge), where 11 of 40 passing kernels
failed once a case could see their attention; see references/kernel-building.md.

Exit: 0 PASS, 1 FAIL, 3 INCONCLUSIVE, 2 usage. `--self-test` runs hand-worked cases.
"""
import argparse
import json
import math
import os
import struct
import sys
import tempfile

CODE = {"f16": "e", "f32": "f", "f64": "d"}


def numbers(raw, dtype):
    n, rest = divmod(len(raw), struct.calcsize(CODE[dtype]))
    if rest:
        raise ValueError(f"{len(raw)} bytes is not a whole number of {dtype} values")
    return struct.unpack(f"<{n}{CODE[dtype]}", raw)


def errors(ref, new, tol):
    """(wrong count, text) of one output against its reference. tol is None for bitwise, else (rtol, atol_rms)."""
    if len(new[0]) != len(ref[0]):
        return max(1, len(ref[1])), f"size {len(new[1])} values, reference {len(ref[1])}"
    r, c = ref[1], new[1]
    rms = math.sqrt(math.fsum(x * x for x in r) / len(r))
    if tol is None:
        size = len(ref[0]) // len(r)
        wrong = [i for i in range(len(r)) if ref[0][i * size:(i + 1) * size] != new[0][i * size:(i + 1) * size]]
    else:
        wrong = [i for i in range(len(r)) if not abs(c[i] - r[i]) <= tol[1] * rms + tol[0] * abs(r[i])]
    if not all(map(math.isfinite, c)):
        return max(1, len(wrong)), f"{sum(not math.isfinite(x) for x in c)} values not finite"
    abs_err = max(abs(a - b) for a, b in zip(c, r))
    rel_err = max((abs(a - b) / abs(b) for a, b in zip(c, r) if b), default=0.0)
    ratio = math.sqrt(math.fsum(x * x for x in c) / len(c)) / rms
    first = f", first at {wrong[0]}: {c[wrong[0]]:.6g} for {r[wrong[0]]:.6g}" if wrong else ""
    return len(wrong), (f"{len(wrong)} of {len(r)} wrong{first}; max abs {abs_err:.3g} ({abs_err / rms:.2g} of rms), "
                        f"max rel {rel_err:.3g}, norm ratio {ratio:.6f}")


def judge(cases, tol, dtype, read):
    """(verdict, lines). read(path) gives the bytes of one buffer."""
    lines, fails, unsure, caught, tried = [], [], [], {}, set()
    if not isinstance(cases, list) or not cases:
        return "INCONCLUSIVE", ["no cases"]

    def load(path):
        raw = read(path)
        return raw, numbers(raw, dtype)

    def one(name, c):
        ref = load(c["reference"])
        if not ref[1] or not all(map(math.isfinite, ref[1])) or not any(ref[1]):
            unsure.append(f"{name}: the reference is empty, all zero or not finite")
            return
        new = load(c["candidate"])
        wrong, text = errors(ref, new, tol)
        lines.append(f"{'FAIL' if wrong else 'ok  '} {name}: {text}")
        if wrong:
            fails.append(name)
        differ = sum(read(p) != new[0] for p in c.get("repeats", []))
        if differ:
            fails.append(name)
            lines.append(f"FAIL {name}: {differ} of {len(c['repeats'])} repeats of the same input gave other bits")
        if not c.get("repeats"):
            unsure.append(f"{name}: no repeats, so nothing shows it gives the same answer twice")
        for m, path in c.get("mutants", {}).items():
            tried.add(m)
            if errors(ref, load(path), tol)[0]:
                caught.setdefault(m, []).append(name)

    for i, c in enumerate(cases, 1):
        name = c.get("case", f"case {i}") if isinstance(c, dict) else f"case {i}"
        try:
            one(name, c)
        except (OSError, ValueError, KeyError, TypeError) as e:
            unsure.append(f"{name}: cannot be read: {type(e).__name__} {e}")
    for m in sorted(tried):
        lines.append(f"mutant '{m}': " + (f"caught by {len(caught[m])} case(s)" if m in caught else "PASSED EVERY CASE"))
        if m not in caught:
            unsure.append(f"mutant '{m}' passes: this test cannot see that fault")
    if not tried:
        unsure.append("no mutants: nothing shows this test can fail")
    lines += [f"unsure: {u}" for u in unsure]
    verdict = "FAIL" if fails else ("INCONCLUSIVE" if unsure else "PASS")
    return verdict, lines + [f"KERNEL {verdict}"]


def self_test():
    def f32(*v):
        return struct.pack(f"<{len(v)}f", *v)
    # Reference 3, 4, 0, 0: rms = sqrt(25 / 4) = 2.5. With rtol 0 and atol 0.01 of rms the limit is 0.025.
    ref, near, far = f32(3, 4, 0, 0), f32(3, 4.0155, 0, 0), f32(3, 4.03125, 0, 0)
    # A small output, rms 0.0125. All zeros is wrong by 0.0125 a value: inside a fixed 0.05, far outside 0.01 * rms.
    small, zeros = f32(.0125, -.0125), f32(0, 0)
    loose = (0.0, 4.0)     # 4 * 0.0125 = 0.05, the fixed limit that let an all-zeros kernel pass on KernelBench
    ok, bad = (0.0, 0.01), 0

    def check(name, want, tol, has, **case):
        nonlocal bad
        got, lines = judge([{"case": "c", **case}] if case else [], tol, "f32", lambda b: b)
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
    check("NaN", "FAIL", ok, "1 values not finite", reference=ref, candidate=f32(3, 4, 0, math.nan), repeats=[], mutants=m)
    check("short output", "FAIL", ok, "size 3 values", reference=ref, candidate=f32(3, 4, 0), repeats=[], mutants=m)
    check("dead reference", "INCONCLUSIVE", ok, "all zero", reference=zeros, candidate=zeros, repeats=[zeros], mutants={"x": ref})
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


def main(argv):
    if argv == ["--self-test"]:
        return self_test()
    if not argv:
        print(__doc__)
        return 2
    p = argparse.ArgumentParser()
    p.add_argument("cases")
    p.add_argument("--bitwise", action="store_true")
    p.add_argument("--rtol", type=float)
    p.add_argument("--atol-rms", type=float)
    p.add_argument("--dtype", choices=sorted(CODE), default="f32")
    a = p.parse_args(argv)
    if a.bitwise == (a.rtol is not None and a.atol_rms is not None) or (a.rtol is None) != (a.atol_rms is None):
        p.error("say --bitwise, or both --rtol and --atol-rms (written in the plan before the data)")
    here = os.path.dirname(os.path.abspath(a.cases))

    def read(path):
        with open(os.path.join(here, path), "rb") as f:
            return f.read()
    try:
        with open(a.cases) as f:
            cases = json.load(f)
    except (OSError, ValueError) as e:
        print(f"KERNEL INCONCLUSIVE: the cases cannot be read: {e}")
        return 3
    print(f"applied: {'bitwise' if a.bitwise else f'rtol {a.rtol}, atol {a.atol_rms} of rms'}, {a.dtype}")
    verdict, lines = judge(cases, None if a.bitwise else (a.rtol, a.atol_rms), a.dtype, read)
    print("\n".join(lines))
    return {"PASS": 0, "FAIL": 1, "INCONCLUSIVE": 3}[verdict]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
