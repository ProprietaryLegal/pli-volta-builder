#!/usr/bin/env python3
"""machine_code.py : what the compiler really made. The library is read, not the source: registers, stack, size, and whether two builds are the same.

  machine_code.py show LIBRARY [--only A,B] [--strict]
      Each program: registers a thread, how many warps an SM can hold at once with them, KB of text, shared memory, stack.
      --strict ends with 1 where a program puts something on the stack (it ran out of registers, or an array is indexed by what was loaded) or
      holds a trap (a kernel that stops itself stops everybody's work on the card)
  machine_code.py compare OLD NEW --want same | other [--only A,B]
      same    is the library that will be delivered the one that was measured?
      other   is there anything new in this build? Ask it before every test of a broken form, before every comparison of old and new: a copied object
              file, a path that points elsewhere, a source that a network drive shows late, and the test runs on the old program and passes
      Every instruction counts, and every number that the programs look up in a table or a bank of constants; names of files and hashes in the names of
      programs do not. Ends with 1 when it is not what you want
  machine_code.py layer LIBRARY ... --programs A,B,C [--keeps 128]
      The programs that run one after another, a layer or a round, together: an SM of a V100 keeps 128 KB of text. Beyond that each launch fetches its
      text again (references/volta-facts.md), and a join that wins alone loses in the round. Ends with 1 when they do not fit
  machine_code.py waits LIBRARY [--only A,B] [--near 8]
      Loads from the card's memory whose value is used within so many instructions: there the warp stands for some hundred clocks. Often it is a choice
      (`page there ? load : 0`) that the compiler put behind each load. Ask for everything first, then choose

LIBRARY is what nvcc made: .so, .o, .cubin, .fatbin or a program. A, B: parts of the names. --arch sm_70 is what is read.
cuobjdump and cu++filt come with CUDA; they are looked for in $CUDA_HOME/bin, then in PATH. Another generation: other numbers for the warps and the
128 KB; the rest holds. Exit: 0 yes, 1 no, 2 usage, 3 INCONCLUSIVE: no machine code to read.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # Python leaves it out where PYTHONSAFEPATH is set
from whole_pass import short

LINE = re.compile(r"^\s*/\*([0-9a-f]{4,})\*/\s*(.*?)\s*;\s*/\* (0x[0-9a-f]{16}) \*/")
SECOND = re.compile(r"^\s*/\* (0x[0-9a-f]{16}) \*/\s*$")
FUNCTION = re.compile(r"^\s*Function : (\S+)")
USAGE = re.compile(r"REG:(\d+) STACK:(\d+) SHARED:(\d+)")
SECTION = re.compile(r"(?:\.section )?(\.\S+)(?:\s+RELA?)?")
Tables = tuple[tuple[str, tuple[str, ...]], ...]         # where they lie, and their numbers as 32-bit words


class Unread(Exception):
    """There is no machine code to answer from; the text says why."""


@dataclass(frozen=True)
class Program:
    name: str
    code: tuple[tuple[str, str], ...]           # instruction as text, and its 128 bits
    registers: int
    stack: int
    shared: int
    tables: Tables

    @property
    def kb(self) -> float:
        return len(self.code) * 16 / 1024


def warps_at_once(registers: int) -> int:
    """65,536 registers an SM, a quarter for each scheduler; a warp takes 32 for each register of a thread, given out in eights; 16 warps a scheduler at most."""
    return 4 * min(16, 512 // (max(registers, 1) + 7 & ~7))


def tool(name: str) -> str:
    home = os.environ.get("CUDA_HOME")
    if home and (Path(home) / "bin" / name).exists():
        return str(Path(home) / "bin" / name)
    if found := shutil.which(name):
        return found
    raise Unread(f"there is no {name} here (it comes with CUDA; set CUDA_HOME or PATH)")


def call(*command: str, words: str | None = None) -> str:
    r = subprocess.run(command, input=words, capture_output=True, text=True, errors="replace")
    if r.returncode:
        raise Unread(f"{Path(command[0]).name} failed on {command[-1]}: {(r.stderr or r.stdout).strip()[:300]}")
    return r.stdout


def looked_up(dump: str, code: dict[str, list[tuple[str, str]]]) -> dict[str, Tables]:
    """What each program looks up beside its instructions: the constants of its own, and of the banks and tables that all programs of its source file share
    those that its code names. Only what stands in them counts: the names of the sections and tables hold the name of the source file."""
    out: dict[str, Tables] = {}
    for elf in re.split(r"(?m)^\d\dbit elf: .*$", dump)[1:]:
        held: dict[str, list[list[str]]] = {}
        at: list[list[str]] | None = None
        for line in elf.splitlines():
            if m := SECTION.fullmatch(line):
                rows = held.setdefault(m[1], [])
                at = rows if re.match(r"\.symtab|\.nv\.constant[1-9]|\.nv\.global\.init|\.rela?\.", m[1]) else None
            elif at is not None and line.strip():
                at.append(line.split())
        numbers = lambda section: tuple(w for row in held.get(section, []) for w in row)
        symbols = [row for row in held.get(".symtab", []) if len(row) == 7 and row[0].startswith("0x")]         # index, value, size, info, other, section, name
        init = {row[5] for row in symbols if row[6] == ".nv.global.init"}
        table = {row[6]: numbers(".nv.global.init")[int(row[1], 16) // 4: (int(row[1], 16) + int(row[2], 16) + 3) // 4] for row in symbols if row[5] in init}
        for raw in (name[len(".text."):] for name in held if name.startswith(".text.")):
            text = "\n".join(t for t, _ in code.get(raw, []))
            mine = [(f"bank {bank} of its own", numbers(f".nv.constant{bank}.{raw}")) for bank in "123456789" if f".nv.constant{bank}.{raw}" in held]
            points = [("the code", row) for kind in ("rel", "rela") for row in held.get(f".{kind}.text.{raw}", [])]           # a table whose address stands in the code
            for bank in sorted(set(re.findall(r"\bc\[0x([1-9])\]", text))):
                if f".nv.constant{bank}" in held:
                    mine.append((f"bank {bank} of its file", numbers(f".nv.constant{bank}")))
                places = {int(x, 16) & ~7 for x in re.findall(rf"\bc\[0x{bank}\]\[0x([0-9a-f]+)\]", text)}         # an address takes eight bytes there
                every = re.search(rf"\bc\[0x{bank}\]\[U?R", text)
                points += [(f"bank {bank}", row) for kind in ("rel", "rela") for row in held.get(f".{kind}.nv.constant{bank}", []) if every or int(row[0], 16) in places]
            out[raw] = tuple(mine + [(f"a table in the card's memory (its address stands in {where} at {row[0]})", table[row[1]]) for where, row in points if row[1] in table])
    if lost := set(code) - set(out):
        raise Unread(f"cuobjdump names {min(lost)} with -sass and not with -elf")
    return out


def read(library: Path, arch: str) -> dict[str, Program]:
    if not library.is_file():
        raise FileNotFoundError(f"there is no file {library}")
    dump = tool("cuobjdump")
    code: dict[str, list[tuple[str, str]]] = {}
    mine: list[tuple[str, str]] = []
    for line in call(dump, "-sass", "-arch", arch, str(library)).splitlines():
        if m := FUNCTION.match(line):
            mine = code.setdefault(m[1], [])
            if mine:
                raise Unread(f"{library} holds {m[1]} twice")
        elif m := LINE.match(line):
            mine.append((re.sub(r"\s+", " ", m[2]), m[3]))
        elif (m := SECOND.match(line)) and mine:
            mine[-1] = (mine[-1][0], mine[-1][1] + m[1][2:])
    if not code:
        raise Unread(f"no machine code for {arch} in {library} (only PTX, or another card's? build with -gencode=arch=compute_70,code=sm_70)")
    usage: dict[str, tuple[int, int, int]] = {}
    name = ""
    for line in call(dump, "-res-usage", "-arch", arch, str(library)).splitlines():
        if m := re.match(r"\s*Function (\S+):", line):
            name = m[1]
        elif m := USAGE.search(line):
            usage[name] = (int(m[1]), int(m[2]), int(m[3]))
    raw = list(code)
    plain = call(tool("cu++filt"), words="\n".join(raw) + "\n").splitlines()
    if len(plain) != len(raw) or (lost := set(raw) - set(usage)):
        raise Unread(f"cuobjdump and cu++filt do not agree about {library}: {len(raw)} programs, {len(plain)} names, no registers for {len(set(raw) - set(usage))}")
    names = [short(p) for p in plain]
    names = [p if names.count(n) > 1 else n for n, p in zip(names, plain)]              # two of one short name keep their long ones
    tables = looked_up(call(dump, "-elf", "-arch", arch, str(library)), code)
    return {n: Program(n, tuple(code[r]), *usage[r], tables[r]) for n, r in zip(names, raw)}


def chosen(programs: dict[str, Program], only: str) -> dict[str, Program]:
    parts = [p for p in only.split(",") if p]
    if none := [p for p in parts if not any(p in n for n in programs)]:
        raise Unread(f"{none[0]!r} is in the name of no program")
    return {n: p for n, p in programs.items() if not parts or any(x in n for x in parts)}


def show(programs: dict[str, Program], strict: bool) -> int:
    wide = max(map(len, programs)) + 2
    print(f"{'program':<{wide}}{'registers':>10}{'warps an SM':>12}{'instructions':>13}{'KB':>7}{'shared':>8}{'stack':>7}")
    for p in sorted(programs.values(), key=lambda p: -p.kb):
        print(f"{p.name:<{wide}}{p.registers:>10}{warps_at_once(p.registers):>12}{len(p.code):>13}{p.kb:>7.1f}{p.shared:>8}{p.stack:>7}")
    print(f"{len(programs)} program{'s' * (len(programs) > 1)}, {sum(p.kb for p in programs.values()):.1f} KB of text")
    if not strict:
        return 0
    bad = [f"{p.name}: {p.stack} bytes on the stack" for p in programs.values() if p.stack] + [f"{p.name}: a trap" for p in programs.values() if any("BPT.TRAP" in t for t, _ in p.code)]
    print("\n".join(bad) if bad else "nothing on the stack, no trap")
    return 1 if bad else 0


def beside(old: Program, new: Program) -> str:
    """Where two programs of the same instructions differ."""
    for (where, a), (_, b) in zip(old.tables, new.tables):
        if a != b:
            at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            words = [t[at] if at < len(t) else "(the end)" for t in (a, b)]
            return f"what it looks up is not: {where}, number {at}, is {words[0]} in the old one, {words[1]} in the new one"
    if len(old.tables) != len(new.tables):
        return f"it looks up {len(old.tables)} tables in the old one, {len(new.tables)} in the new one"
    return ", ".join(f"{what} {a} in the old one, {b} in the new one" for what, a, b in (("registers", old.registers, new.registers), ("stack", old.stack, new.stack), ("shared memory", old.shared, new.shared)) if a != b)


def compare(old: dict[str, Program], new: dict[str, Program], want: str) -> int:
    both = [n for n in old if n in new]
    if not both:
        raise Unread("the two have no program in common")
    lines = [f"{n}: only in the {side} one" for side, a, b in (("old", old, new), ("new", new, old)) for n in a if n not in b]
    changed = [n for n in both if old[n] != new[n]]
    for n in changed:
        a, b = old[n].code, new[n].code
        if a == b:
            lines.append(f"{n}: every instruction is the same, {beside(old[n], new[n])}")
            continue
        at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        words = [c[at][0] if at < len(c) else "(the end)" for c in (a, b)]
        lines.append(f"{n}: instruction {at} is `{words[0]}` in the old one, `{words[1]}` in the new one" + (f"; {len(a)} and {len(b)} instructions" if len(a) != len(b) else ""))
    print("\n".join(lines[:40]) + "\n" * bool(lines) + (f"({len(lines) - 40} more)\n" if len(lines) > 40 else ""), end="")
    if not lines:
        print(f"SAME: {len(both)} program{'s' * (len(both) != 1)}, every instruction and every number they look up" + (": nothing else was built. A test of this build is a test of the old one" if want == "other" else ""))
    else:
        print(f"OTHER: {len(changed)} of {len(both)} programs")
    return 0 if (want == "other") == bool(lines) else 1


def layer(libraries: list[dict[str, Program]], names: str, keeps: float) -> int:
    seen: dict[str, Program] = {}
    for lib in libraries:
        seen = lib | seen
    try:
        got = chosen(seen, names)
    except Unread as e:             # a layer without one of its programs is not the layer that was asked for
        raise ValueError(str(e)) from e
    kb = sum(p.kb for p in got.values())
    for p in sorted(got.values(), key=lambda p: -p.kb):
        print(f"{p.kb:8.1f} KB  {p.name}")
    fits = kb <= keeps
    print(f"{kb:.1f} KB of text in {len(got)} programs; an SM keeps {keeps:g}: " + ("they fit" if fits else "each of them fetches its text again when its turn comes. Shorter programs, or fewer forms of them, before more joins"))
    return 0 if fits else 1


def waits(programs: dict[str, Program], near: int) -> int:
    """For each load from the card's memory: how many instructions until its value is used?"""
    for p in programs.values():
        text = [t for t, _ in p.code]
        back = [(int(m[1], 16) // 16, i) for i, t in enumerate(text) if (m := re.search(r"\bBRA (?:\w+, )?0x([0-9a-f]+)", t)) and int(m[1], 16) // 16 < i]
        found = []
        for i, t in enumerate(text):
            m = re.match(r"(?:@!?U?P\w+ )?LDG(\S*) R(\d+)", t)
            if not m:
                continue
            mine = set(range(int(m[2]), int(m[2]) + (4 if ".128" in m[1] else 2 if ".64" in m[1] else 1)))
            for j in range(i + 1, min(i + near + 1, len(text))):
                op = re.sub(r"^@!?U?P\w+ ", "", text[j])
                registers = [int(r) for r in re.findall(r"\bR(\d+)\b", op)]
                stores = op.startswith(("ST", "ATOM", "BRA", "ISETP", "FSETP", "EXIT")) or op.split(" ")[0].endswith(".SETP")
                if mine & set(registers if stores else registers[1:]):
                    found.append((i, j - i, t, op, next((f"in a loop of {b - a + 1} instructions, " for a, b in sorted(back, key=lambda x: x[1] - x[0]) if a <= i <= b), "")))
                    break
                if not stores and registers and registers[0] in mine or op == "BRA":
                    break
        print(f"{p.name}: " + (f"{len(found)} load{'s' * (len(found) > 1)} waited for within {near} instructions" if found else f"no load is waited for within {near} instructions"))
        for i, d, t, use, where in sorted(found, key=lambda f: (not f[4], f[0]))[:12]:
            print(f"   {16 * i:#06x}  {t:<44} {where}used {d} instruction{'s' * (d > 1)} on: {use}")
        if len(found) > 12:
            print(f"   and {len(found) - 12} more")
    return 0


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    p = argparse.ArgumentParser(description="What the compiler really made. The full text: machine_code.py without arguments.")
    sub = p.add_subparsers(dest="mode", required=True)
    for name in ("show", "compare", "layer", "waits"):
        q = sub.add_parser(name)
        q.add_argument("libraries", type=Path, nargs=2 if name == "compare" else "+" if name == "layer" else 1)
        q.add_argument("--arch", default="sm_70")
        q.add_argument("--only", default="")
        if name == "show":
            q.add_argument("--strict", action="store_true")
        if name == "compare":
            q.add_argument("--want", choices=("same", "other"), required=True)
        if name == "layer":
            q.add_argument("--programs", required=True)
            q.add_argument("--keeps", type=float, default=128)
        if name == "waits":
            q.add_argument("--near", type=int, default=8)
    a = p.parse_args(argv)
    try:
        libraries = [read(f, a.arch) for f in a.libraries]
        if a.mode == "layer":
            return layer(libraries, a.programs, a.keeps)
        wanted = chosen({n: p for x in libraries for n, p in x.items()}, a.only)        # one that only the old or only the new library has is no misspelt name
        libraries = [{n: p for n, p in x.items() if n in wanted} for x in libraries]
        if a.mode == "compare":
            return compare(*libraries, a.want)
        return show(libraries[0], a.strict) if a.mode == "show" else waits(libraries[0], a.near)
    except Unread as e:
        print(f"INCONCLUSIVE: {e}")
        return 3
    except (OSError, ValueError) as e:
        print(f"cannot answer: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
