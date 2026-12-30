#!/usr/bin/env python3
"""machine_code.py on small_programs.cu and look_up.cu, built for a V100. `Recorded` needs no toolkit: a stand-in gives the words that cuobjdump gave.
`Built` asks a real nvcc of CUDA 12. What the tool must say comes from elsewhere: registers, stack and shared memory from the compiler's own words
(-Xptxas=-v), the size of the text from the ELF sections (readelf), the distances between a load and its use from reading the code, the bits of a number
in a table from IEEE 754 (Python's struct)."""
from __future__ import annotations

import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = str(HERE.parent / "scripts/machine_code.py")
WORDS = (HERE / "recorded_code.txt").read_text()
PART = dict(part.split("\n", 1) for part in WORDS.split("\n=== ")[1:])
TABLES = dict(part.split("\n", 1) for part in (HERE / "recorded_tables.txt").read_text().split("\n=== ")[1:])
bits = lambda kind, number: f"0x{struct.unpack('<I', struct.pack(kind, number)[:4])[0]:08x}"        # the first 32 of a number, as they lie in memory
# look_up.cu with one number in a table changed: the text, what it becomes, the program that looks it up, the bits before and after. No instruction is another.
NUMBERS = {"scale": ("2.0f, 3.0f, 4.0f", "2.0f, 3.5f, 4.0f", "scales", bits("<f", 3.0), bits("<f", 3.5)),
           "step": ("5.0f, 7.0f", "5.5f, 7.0f", "steps", bits("<f", 5.0), bits("<f", 5.5)),
           "own": ("3.14159265358979", "3.14159265358978", "own_number", bits("<d", 3.14159265358979), bits("<d", 3.14159265358978))}
# registers, KB of text, stack, shared bytes
WANT = {"stops_the_card": ("8", "0.2", "0", "0"), "on_the_stack": ("12", "0.4", "1024", "0"), "shared_sum": ("12", "0.2", "0", "1024"),
        "waits_each_time": ("12", "0.4", "0", "0"), "asks_ahead": ("14", "0.5", "0", "0")}


class Tool(unittest.TestCase):
    path = ""

    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name)

    def says(self, want: int, *argv: str) -> str:
        r = subprocess.run([sys.executable, TOOL, *argv], cwd=self.home, capture_output=True, text=True, timeout=120, env={**os.environ, "PATH": f"{self.path}:{os.environ['PATH']}"})
        self.assertEqual(r.returncode, want, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def row(self, text: str, name: str) -> list[str]:
        rows = [line.split() for line in text.splitlines() if line.split()[:1] == [name]]
        self.assertEqual(len(rows), 1, text)
        return rows[0][1:]

    def look(self, small: str, changed: str, words: str) -> None:
        text = self.says(0, "show", small)
        for name, (registers, kb, stack, shared) in WANT.items():
            row = self.row(text, name)
            self.assertEqual((row[0], row[3], row[5], row[4]), (registers, kb, stack, shared), name)
            self.assertEqual(row[1], "64")                      # with 32 registers or fewer the most an SM can hold, 64 warps, are there at once
        self.assertIn("5 programs, 1.8 KB of text", text)       # 256 + 384 + 256 + 384 + 512 = 1,792 bytes
        text = self.says(1, "show", small, "--strict")
        self.assertIn("on_the_stack: 1024 bytes on the stack", text)
        self.assertIn("stops_the_card: a trap", text)
        self.assertIn("nothing on the stack, no trap", self.says(0, "show", small, "--strict", "--only", "shared_sum,asks_ahead"))
        # The names of these programs hold the name of their file; other words in a comment change nothing in what is built.
        self.assertIn("SAME: 5 programs", self.says(0, "compare", small, words, "--want", "same"))
        self.assertIn("nothing else was built", self.says(1, "compare", small, words, "--want", "other"))
        text = self.says(0, "compare", small, changed, "--want", "other")
        self.assertIn("OTHER: 1 of 5 programs", text)
        self.assertRegex(text, r"shared_sum.*instruction 8 .*0x200.*0x100")
        self.assertIn("OTHER", self.says(1, "compare", small, changed, "--want", "same"))
        self.assertIn("nothing else was built", self.says(1, "compare", small, changed, "--want", "other", "--only", "asks_ahead"))
        self.assertIn("no program", self.says(3, "compare", small, changed, "--want", "other", "--only", "asks_behind"))
        self.assertIn("'asks_behind' is in the name of no program", self.says(3, "compare", small, changed, "--want", "same", "--only", "asks_ahead,asks_behind"))      # the other one is the same, and that is no answer
        text = self.says(0, "waits", small, "--near", "8", "--only", "waits_each_time,asks_ahead")
        self.assertRegex(text, r"asks_ahead: +no load")
        self.assertEqual(re.findall(r"used (\d+) instruction", text), ["2", "2", "4", "5"])     # 0x50 -> 0x70, 0x60 -> 0x80, 0xd0 -> 0x110, 0xe0 -> 0x130
        self.assertEqual(re.findall(r"used (\d+) instruction", self.says(0, "waits", small, "--near", "20", "--only", "asks_ahead")), ["18", "17"])
        self.assertIn("in a loop", self.says(0, "waits", small, "--only", "on_the_stack"))

    def look_at_tables(self) -> None:
        """What a program looks up belongs to it: a constant of its own, the bank that all programs of its file share, a table in the card's memory."""
        for name, (_, _, program, before, after) in NUMBERS.items():
            with self.subTest(name):
                text = self.says(0, "compare", "look_up.so", f"{name}.so", "--want", "other")
                self.assertRegex(text, rf"(?m)^{program}: every instruction is the same, .*{before}.*{after}")
                self.assertIn("OTHER: 1 of 4 programs", text)
                self.assertIn("OTHER: 1 of 4 programs", self.says(1, "compare", "look_up.so", f"{name}.so", "--want", "same"))
                self.assertIn("nothing else was built", self.says(1, "compare", "look_up.so", f"{name}.so", "--want", "other", "--only", "plain"))
        # The same source under another name: that name stands in the names of the tables and of their sections, and changes nothing.
        self.assertIn("SAME: 4 programs", self.says(0, "compare", "look_up.so", "renamed.so", "--want", "same"))

    def broken(self, want: int, says: str, build: list[str], new: str, file: str = "small_programs.cu", old: str = "part[threadIdx.x ^ 128]") -> None:
        shutil.copy(HERE / file, self.home / "small.cu") if (HERE / file).exists() else (self.home / "small.cu").write_text(file)
        (self.home / "FAULTS.json").write_text(json.dumps({"build": build, "faults": [{"name": "another-place", "file": "small.cu", "what": "sums from another place", "where": "card", "old": old, "new": new}]}))
        r = subprocess.run([sys.executable, str(HERE.parent / "scripts/make_broken.py"), "FAULTS.json", "out"], cwd=self.home, capture_output=True, text=True, timeout=120, env={**os.environ, "PATH": f"{self.path}:{os.environ['PATH']}"})
        self.assertEqual(r.returncode, want, r.stdout + r.stderr)
        self.assertIn(says, r.stdout)


class Recorded(Tool):
    def setUp(self) -> None:
        super().setUp()
        self.path = str(self.home / "bin")
        (self.home / "bin").mkdir()
        old, new = PART["the other line"].splitlines()[:2]
        sass, names = PART["-sass"], dict(line.split(" ", 1) for line in PART["names"].splitlines())
        self.assertEqual(sass.count(old), 1)
        rename = lambda text, file: text.replace("35_GLOBAL__N__3cdc14bc_8_small_cu_run", {"changed": "38_GLOBAL__N__3fb013c0_10_changed_cu_run", "words": "35_GLOBAL__N__92417752_8_words_cu_run"}.get(file, "35_GLOBAL__N__3cdc14bc_8_small_cu_run"))
        said = {f: {"-sass": rename(sass.replace(old, new) if f == "changed" else sass, f), "-res-usage": rename(PART["-res-usage"], f), "-elf": rename(PART["-elf"], f)} for f in ("small", "changed", "words")}
        look_up = {k: TABLES[k] for k in ("-sass", "-res-usage", "-elf")}
        names |= dict(line.split(" ", 1) for line in TABLES["names"].splitlines())
        said |= {"look_up": look_up, "renamed": {k: v.replace("0c77e1de_10_look_up", "fa39a195_10_lt_same") for k, v in look_up.items()}}
        for name in NUMBERS:
            one, other = TABLES[name].splitlines()[:2]
            self.assertEqual(look_up["-elf"].count(one), 1)
            said[name] = look_up | {"-elf": look_up["-elf"].replace(one, other)}
        # A library is what its own text names (a "compiler" that copies), or else its file name.
        (self.home / "bin/cuobjdump").write_text(f"#!{sys.executable}\nimport sys\nfrom pathlib import Path\nsaid = {said!r}\nf = Path(sys.argv[-1])\nf = f.read_text().strip() if f.read_text().strip() in said else f.stem\nprint(next(said[f][w] for w in sys.argv if w in said[f]) if f in said else 'no such code')\n")
        (self.home / "bin/cu++filt").write_text(f"#!{sys.executable}\nimport sys\nnames = {names!r}\nprint('\\n'.join(names.get(n.strip(), n.strip()) for n in sys.stdin))\n")
        for f in ("cuobjdump", "cu++filt"):
            (self.home / "bin" / f).chmod(0o755)
        for f in ("small", "changed", "words", "empty", "look_up", "renamed", *NUMBERS):
            (self.home / f"{f}.so").write_text(f"{f}.so")

    def test_what_the_toolkit_said(self) -> None:
        self.look("small.so", "changed.so", "words.so")

    def test_a_number_in_a_table(self) -> None:
        self.look_at_tables()

    def test_a_broken_form_with_a_wrong_number_in_a_table(self) -> None:
        self.broken(0, "another-place: sums from another place", ["cp", "{src}", "{out}"], "step", file="look_up", old="look_up")
        self.broken(1, "its machine code is that of the good kernel", ["cp", "{src}", "{out}"], "renamed", file="look_up", old="look_up")

    def test_the_text_of_a_layer(self) -> None:
        """What an SM keeps of a program's text is 128 KB on Volta. Four programs of 1.5 KB fit a card that keeps 2, not one that keeps 1."""
        four = "shared_sum,waits_each_time,asks_ahead,on_the_stack"       # 256 + 384 + 512 + 384 = 1,536 bytes
        self.assertIn("1.5 KB of text in 4 programs", self.says(0, "layer", "small.so", "changed.so", "--programs", four))
        self.assertIn("each of them fetches its text again", self.says(1, "layer", "small.so", "--programs", four, "--keeps", "1"))
        self.assertIn("'gate' is in the name of no program", self.says(2, "layer", "small.so", "--programs", "gate"))

    def test_what_cannot_be_read_is_no_answer(self) -> None:
        self.assertIn("INCONCLUSIVE: no machine code for sm_70", self.says(3, "show", "empty.so"))
        self.assertIn("INCONCLUSIVE", self.says(3, "compare", "small.so", "empty.so", "--want", "other"))
        self.assertIn("there is no file", self.says(2, "show", "gone.so"))

    def test_a_broken_form_that_was_not_built(self) -> None:
        """The build "succeeds" and the library is the old one, as when a script takes a copied object file for a fresh one: make_broken.py must see it, also
        when nobody told it how to look (no `code` in the list of faults)."""
        self.broken(1, "its machine code is that of the good kernel", ["cp", "{src}", "{out}"], "part[threadIdx.x ^ 64]")

    def test_how_many_warps_an_sm_holds(self) -> None:
        """65,536 registers of an SM, a quarter to each of four schedulers, 32 a warp for each register of a thread, given out in eights: 255 leave room for
        2 warps a scheduler, 128 for 4, 129 (136) for 3, 64 for 8, 33 (40) for 12."""
        sys.path.insert(0, str(Path(TOOL).parent))
        from machine_code import warps_at_once
        self.assertEqual([warps_at_once(r) for r in (255, 129, 128, 64, 33, 32, 8)], [8, 12, 16, 32, 48, 64, 64])


@unittest.skipUnless(shutil.which("nvcc") and "release 12." in subprocess.run(["nvcc", "--version"], capture_output=True, text=True).stdout, "no nvcc of CUDA 12 here")
class Built(Tool):
    def test_a_real_build(self) -> None:
        small = (HERE / "small_programs.cu").read_text()
        for name, text in (("small", small), ("changed", small.replace("threadIdx.x ^ 128", "threadIdx.x ^ 64")), ("words", small.replace("// Sums in", "// Many sums in\n// ")), ):
            (self.home / f"{name}.cu").write_text(text)
            subprocess.run(["nvcc", "-O3", "-std=c++17", "-arch=sm_70", "-Wno-deprecated-gpu-targets", "-shared", "-Xcompiler=-fPIC", f"{name}.cu", "-o", f"{name}.so"], cwd=self.home, check=True, capture_output=True)
        self.look("small.so", "changed.so", "words.so")

    def test_a_number_in_a_real_table(self) -> None:
        source = (HERE / "look_up.cu").read_text()
        texts = {"look_up": source, "renamed": source, "fewer": re.sub(r"__global__ void own_number.*\n|own_number<<<.*?;", "", source)} | {n: source.replace(x[0], x[1]) for n, x in NUMBERS.items()}
        self.assertEqual(len(set(texts.values())), len(texts) - 1)
        for name, text in texts.items():
            (self.home / f"{name}.cu").write_text(text)
        builds = [subprocess.Popen(["nvcc", "-O3", "-std=c++17", "-arch=sm_70", "-Wno-deprecated-gpu-targets", "-shared", "-Xcompiler=-fPIC", f"{name}.cu", "-o", f"{name}.so"], cwd=self.home, stderr=subprocess.DEVNULL) for name in texts]
        self.assertEqual([b.wait() for b in builds], [0] * len(builds))
        self.look_at_tables()
        # a program that only one of the two has is told, and is no misspelt name
        self.assertIn("own_number: only in the old one", self.says(0, "compare", "look_up.so", "fewer.so", "--want", "other", "--only", "plain,own_number"))

    def test_real_broken_forms(self) -> None:
        nvcc = ["nvcc", "-O3", "-std=c++17", "-arch=sm_70", "-Wno-deprecated-gpu-targets", "-shared", "-Xcompiler=-fPIC", "{src}", "-o", "{out}"]
        old, new, *_ = NUMBERS["step"]
        self.broken(0, "another-place: sums from another place", nvcc, new, file="look_up.cu", old=old)
        self.broken(0, "another-place: sums from another place", nvcc, "part[threadIdx.x ^ 64]")
        self.broken(1, "its machine code is that of the good kernel", nvcc, "part[(threadIdx.x ^ 64) ^ 192]")        # another way to write ^ 128


if __name__ == "__main__":
    unittest.main()
