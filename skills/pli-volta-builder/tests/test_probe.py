#!/usr/bin/env python3
"""probes/volta_probe.cu without a card: its loops on a processor, where the right figures are known beforehand (cuda_on_cpu.h), and its machine
code for sm_70. What it says about a real card is not tested here, and nothing can but a card.

  test_probe.py Processor     needs g++ 11 or later
  test_probe.py MachineCode   needs nvcc and cuobjdump of CUDA 12"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROBE = HERE.parent / "probes/volta_probe.cu"


class Processor(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.probe = f"{folder.name}/probe"
        built = subprocess.run(["g++", "-std=c++20", "-O1", "-fsanitize=address", "-I", str(HERE), "-x", "c++", str(PROBE), "-o", cls.probe, "-pthread"], capture_output=True, text=True)
        if built.returncode:
            raise AssertionError(built.stderr[:3000])

    def run_it(self, what: str, want: int, **settings: str) -> str:
        r = subprocess.run([self.probe, what], capture_output=True, text=True, timeout=300, env=os.environ | settings)
        self.assertEqual(r.returncode, want, f"{r.stdout}\n{r.stderr[:3000]}")
        return r.stdout + r.stderr

    def test_every_figure_is_the_one_that_was_put_in(self) -> None:
        """A launch of 4 MiB at 100 GB/s, 1,000 MHz, two SMs: 41.94304 us, 41,943 clocks."""
        said = self.run_it("all", 0)
        for line in (r"read, plain +100\.0 GB/s +50\.00 bytes an SM and clock +1000 MHz",
                     r"read, evict-first +100\.0 GB/s",
                     r"read from L2 +800\.0 GB/s",                                   # 512 times 64 KiB
                     r"read from L1 +6400\.0 GB/s",                                  # 4 blocks, 1,024 threads, 512 times 8 reads of 16 bytes: 256 MiB
                     r"copy, read and written counted +200\.0 GB/s",
                     r"the driver names 500 MHz: 128 GB/s at most",                  # 500 MHz x 2 x 1,024 bits
                     r"tensor .+ 1\.2 TFLOPS at 1000 MHz .+ 625 FLOP an SM",         # 128 warps, 50 rounds of 4 multiplies of 2,048 FLOP: 52.4 million
                     r"FFMA +one warp: 81\.92 clocks each",                          # 41,943 clocks for 8 rounds of 64
                     r"IMAD .+ 64 warps: +6\.3 results",                             # 64 warps, 32 lanes, 2 rounds of 64: 262,144 in 41,943 clocks
                     r"from the host +41\.94 us each", r"in a recorded graph +41\.94 us each",
                     r"4 multiplies a pass: reads only +45\d clocks a pass, multiplies only +10\d, both +45\d: side by side",
                     r"128 multiplies a pass: reads only +45\d clocks a pass, multiplies only +307\d, both +307\d: side by side",
                     r"both on the whole card: 3 GB/s and 0\.5 TFLOPS at once",      # 128 KiB, and 8 passes of 16 blocks x 6 warps x 12 multiplies
                     r"product +128 rows by 256 columns, 128 deep: 100 % is 4096 clocks of every SM"):       # 4,194,304 multiply-adds, two SMs of 512 a clock
            self.assertRegex(said, line)
        self.assertEqual(re.findall(r"product +(?:the products alone|\+ |the whole).+? (\d+\.\d) %", said), ["9.8"] * 9)              # 4,096 of 41,943 clocks, form after form
        self.assertEqual(re.findall(r"(reading|multiplying) +held up .+: (.+)", said),
                         [("reading", "it is what the kernel waits for"), ("multiplying", "it has time to spare"), ("reading", "it has time to spare"), ("multiplying", "it is what the kernel waits for")])

    def test_work_that_was_not_done_gives_no_figure(self) -> None:
        for what, kernel, line in (("memory", "read_rows<PLAIN>", "read, plain"), ("memory", "read_rows<PAST_L1>", "read from L2"), ("memory", "read_near", "read from L1"), ("memory", "copy_rows", "copy"),
                                   ("tensor", "multiply_only", "tensor"), ("ops", "chain<OP>", "FFMA"), ("ops", "chain<OP>", "LOP3 and FFMA in turn"), ("pipeline", "kernel", "pipeline"), ("pipeline", "(pipeline<true, true>)", "pipeline")):
            with self.subTest(kernel, line=line):
                said = self.run_it(what, 1, SPOIL=f"twice {kernel}")
                self.assertIn(f"INCONCLUSIVE  {line}: the launch did not do the work", said)
                self.assertNotRegex(said, rf"(?m)^\w+ +{line} .*\d MHz")          # and no figure beside it

    def test_every_form_of_a_product_is_proven(self) -> None:
        """Whole numbers drawn by lot: the sums of 128 rows by 256 columns must be the ones the processor finds, else the form gets no figure."""
        said = self.run_it("product", 1, SPOIL="twice product<")
        self.assertEqual(len(re.findall(r"INCONCLUSIVE  product, .+: the launch did not do the work", said)), 9)
        self.assertNotIn("% of the limit", said)

    def test_what_a_part_costs_is_the_step_down_to_its_line(self) -> None:
        said = self.run_it("product", 0, SPOIL="slow product<ROOM | LAID>")
        self.assertEqual(re.findall(r"(\d+\.\d) % of the limit +([+-]\S+|)", said), [("9.8", ""), ("9.8", "+0.0"), ("4.9", "-4.9"), ("9.8", "+4.9"), ("9.8", "+0.0"), ("9.8", "+0.0"), ("9.8", "+0.0"), ("9.8", "+0.0"), ("9.8", "+0.0")])

    def test_a_launch_that_the_card_refused_ends_it(self) -> None:
        for what, kernel in (("launch", "nothing"), ("ops", "chain<OP>"), ("memory", "copy_rows"), ("product", "product<WHOLE>")):
            with self.subTest(kernel):
                self.assertRegex(self.run_it(what, 1, SPOIL=f"refused {kernel}"), r"cudaGetLastError\(\): ")

    def test_an_address_outside_a_buffer_is_found(self) -> None:
        for what, kernel in (("memory", "copy_rows"), ("product", "product<WHOLE>")):
            with self.subTest(kernel):
                self.assertIn("heap-buffer-overflow", self.run_it(what, 1, SPOIL=f"beyond {kernel}"))

    def test_the_method_says_when_the_known_answer_does_not_come_out(self) -> None:
        said = self.run_it("pipeline", 1, READ_CLOCKS="20")       # memory that answers at once: then the reads never limit
        self.assertIn("INCONCLUSIVE  pipeline: what limits is known here", said)

    def test_another_generation_gets_no_figure_of_these_tensor_cores(self) -> None:
        """m8n8k4 is Volta's form. A Pascal has none; from Ampere on it is imitated: right sums on an RTX 3090, at 0.7 % of the speed."""
        for major, why in (("6", "this generation has no tensor cores"), ("8", "left out: ")):
            for what in ("tensor", "product", "pipeline"):
                with self.subTest(major, what=what):
                    said = self.run_it(what, 0, MAJOR=major)
                    self.assertRegex(said, rf"{what} +{why}")
                    self.assertNotIn("clocks", said)

    def test_without_a_word_it_says_what_it_is(self) -> None:
        r = subprocess.run([self.probe], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("volta_probe memory | tensor | ops", r.stdout)


class MachineCode(unittest.TestCase):
    """Compilers take away work whose result nobody needs, and join what they can. So: is it all still there?"""
    @classmethod
    def setUpClass(cls) -> None:
        with tempfile.TemporaryDirectory() as folder:
            r = subprocess.run(["nvcc", "-O3", "-std=c++17", "-arch=sm_70", "-Xptxas", "-v", str(PROBE), "-o", f"{folder}/probe"], capture_output=True, text=True)
            if r.returncode:
                raise AssertionError(r.stderr[-3000:])
            cls.log = r.stdout + r.stderr
            code = subprocess.run(["cuobjdump", "-sass", f"{folder}/probe"], capture_output=True, text=True, check=True).stdout
        cls.of: dict[str, list[str]] = {}
        for part in re.split(r"\n\s+Function : ", code)[1:]:
            name, _, body = part.partition("\n")
            cls.of[name.strip()] = re.findall(r"^\s+/\*[0-9a-f]{4,}\*/\s+(?:@!?U?P\w+\s+)?([A-Z0-9_.]+)", body, re.M)

    def ops(self, kernel: str) -> list[str]:
        found = [v for k, v in self.of.items() if kernel in k]
        self.assertEqual(len(found), 1, kernel)
        return found[0]

    def test_the_chains_are_whole(self) -> None:
        for number, name in enumerate(("FFMA", "LOP3", "IADD3", "SHF", "IMAD", "HFMA2")):
            with self.subTest(name):
                there = sum(op.split(".")[0] == name for op in self.ops(f"chainILi{number}E"))
                self.assertLess(there % 64, 8, f"{there} of them: rounds of 64, and a few around the loop")
                self.assertGreaterEqual(there, 64)
        both = self.ops("chainILi6E")
        self.assertGreaterEqual(min(both.count("FFMA"), both.count("LOP3.LUT")), 32)

    def test_reads_and_multiplies_are_there(self) -> None:
        for kernel, op in (("read_rowsILi0E", "LDG.E.128"), ("read_rowsILi1E", "LDG.E.EF.128"), ("read_rowsILi2E", "LDG.E.128"), ("read_near", "LDG.E.128"), ("pipelineILb1ELb0E", "LDG.E.EF.128"), ("pipelineILb1ELb0E", "STS.128"),
                           ("pipelineILb0ELb1E", "HMMA.884.F32.F32.STEP3"), ("multiply_only", "HMMA.884.F32.F32.STEP3")):
            with self.subTest(kernel, op=op):
                self.assertTrue(any(x.startswith(op) for x in self.ops(kernel)))

    def test_a_product_is_all_there(self) -> None:
        """A step of 32 numbers is eight times sixteen multiplies and eight loads; what the loop fetches and lays is there too."""
        for parts, wanted in ((0, {}), (1, {"LDS.U.64": 64}), (3, {"LDS.U.64": 64, "STS.128": 8}), (7, {"LDS.U.64": 64, "STS.128": 8, "LDG.E.128": 8}), (15, {"STG.E.128": 32}), (15 + 16, {}), (15 + 32, {"LDG.E.128": 8}), (7 + 64, {"STG": 128}), (15 + 128, {"LDG.E.EF.128": 8})):
            ops = self.ops(f"7productILi{parts}E")
            with self.subTest(parts):
                self.assertEqual(sum(op.startswith("HMMA.884.F32.F32.STEP0") for op in ops), 128)
                for op, least in wanted.items():
                    self.assertGreaterEqual(sum(x.startswith(op) for x in ops), least, op)

    def test_no_kernel_spills_or_keeps_a_stack(self) -> None:
        frames = re.findall(r"(\d+) bytes stack frame, (\d+) bytes spill stores, (\d+) bytes spill loads", self.log)
        self.assertGreater(len(frames), 12)
        self.assertEqual(set(frames), {("0", "0", "0")})


if __name__ == "__main__":
    unittest.main()
