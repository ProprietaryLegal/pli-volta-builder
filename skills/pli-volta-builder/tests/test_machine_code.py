#!/usr/bin/env python3
"""machine_code.py on small_programs.cu, built for a V100. `Recorded` needs no toolkit: a stand-in gives the words that cuobjdump gave. `Built` asks a real
nvcc of CUDA 12. What the tool must say comes from elsewhere: registers, stack and shared memory from the compiler's own words (-Xptxas=-v), the size of
the text from the ELF sections (readelf), the distances between a load and its use from reading the code."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = str(HERE.parent / "scripts/machine_code.py")
WORDS = (HERE / "recorded_code.txt").read_text()
PART = dict(part.split("\n", 1) for part in WORDS.split("\n=== ")[1:])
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
        text = self.says(0, "waits", small, "--near", "8", "--only", "waits_each_time,asks_ahead")
        self.assertRegex(text, r"asks_ahead: +no load")
        self.assertEqual(re.findall(r"used (\d+) instruction", text), ["2", "2", "4", "5"])     # 0x50 -> 0x70, 0x60 -> 0x80, 0xd0 -> 0x110, 0xe0 -> 0x130
        self.assertEqual(re.findall(r"used (\d+) instruction", self.says(0, "waits", small, "--near", "20", "--only", "asks_ahead")), ["18", "17"])
        self.assertIn("in a loop", self.says(0, "waits", small, "--only", "on_the_stack"))


    def broken(self, want: int, says: str, build: list[str], new: str) -> None:
        shutil.copy(HERE / "small_programs.cu", self.home / "small.cu")
        (self.home / "FAULTS.json").write_text(json.dumps({"build": build, "faults": [{"name": "another-place", "file": "small.cu", "what": "sums from another place", "where": "card", "old": "part[threadIdx.x ^ 128]", "new": new}]}))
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
        said = {f: {"-sass": rename(sass.replace(old, new) if f == "changed" else sass, f), "-res-usage": rename(PART["-res-usage"], f)} for f in ("small", "changed", "words")}
        (self.home / "bin/cuobjdump").write_text(f"#!{sys.executable}\nimport sys\nfrom pathlib import Path\nsaid = {said!r}\nf = Path(sys.argv[-1]).stem\nprint(said[f]['-sass' if '-sass' in sys.argv else '-res-usage'] if f in said else 'no such code')\n")
        (self.home / "bin/cu++filt").write_text(f"#!{sys.executable}\nimport sys\nnames = {names!r}\nprint('\\n'.join(names.get(n.strip(), n.strip()) for n in sys.stdin))\n")
        for f in ("cuobjdump", "cu++filt"):
            (self.home / "bin" / f).chmod(0o755)
        for f in ("small.so", "changed.so", "words.so", "empty.so"):
            (self.home / f).write_text(f)

    def test_what_the_toolkit_said(self) -> None:
        self.look("small.so", "changed.so", "words.so")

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

    def test_real_broken_forms(self) -> None:
        nvcc = ["nvcc", "-O3", "-std=c++17", "-arch=sm_70", "-Wno-deprecated-gpu-targets", "-shared", "-Xcompiler=-fPIC", "{src}", "-o", "{out}"]
        self.broken(0, "another-place: sums from another place", nvcc, "part[threadIdx.x ^ 64]")
        self.broken(1, "its machine code is that of the good kernel", nvcc, "part[(threadIdx.x ^ 64) ^ 192]")        # another way to write ^ 128


if __name__ == "__main__":
    unittest.main()
