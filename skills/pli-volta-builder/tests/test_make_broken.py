#!/usr/bin/env python3
"""make_broken.py tries the test of a kernel on what it broke: with a real compiler (gcc) and a real test program that calls the library.
A stand-in for the kernel, because no card is needed to see whether a test sees a fault: rows of numbers times a scale."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = str(Path(__file__).resolve().parents[1] / "scripts/make_broken.py")
KERNEL = """void scale(const float* in, float* out, int rows, int width, float by) {
    for (int r = 0; r < rows; ++r)
        for (int i = 0; i < width; ++i) out[r * width + i] = in[r * width + i] * by;
}
"""
# Whole numbers below 100 times 3: what is right is known without the kernel. It looks at every column but the last of a row, and that is its hole.
TEST = """import ctypes, sys
from pathlib import Path
kernel = ctypes.CDLL(str(Path(sys.argv[1]) / "libscale.so"))
rows, width = 4, 8
given = (ctypes.c_float * 32)(*range(1, 33)); got = (ctypes.c_float * 32)(*[-1] * 32)
kernel.scale(given, got, rows, width, ctypes.c_float(3))
wrong = [i for i in range(32) if i % width != 7 and got[i] != 3 * (i + 1)]
if wrong:
    print("some words before it")
    print(f"FAIL {len(wrong)} of 28 wrong, first at row {wrong[0] // width}, column {wrong[0] % width}")
    sys.exit(1)
print("held")
"""
LAST_ROW = {"name": "last-row", "file": "scale.c", "what": "the last row is not stored", "where": "card", "old": "r < rows", "new": "r + 1 < rows"}
LAST_COLUMN = {"name": "last-column", "file": "scale.c", "what": "the last column is not stored", "where": "card", "old": "i < width", "new": "i + 1 < width"}
NOWHERE = {"name": "nowhere", "file": "scale.c", "what": "it writes to address 0", "where": "cpu", "old": "out[r * width + i] =", "new": "((volatile float*)0)[i] ="}


@unittest.skipIf(shutil.which("gcc") is None or shutil.which("objdump") is None, "needs gcc and objdump")
class Tried(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name)
        (self.home / "scale.c").write_text(KERNEL)
        (self.home / "check.py").write_text(TEST)

    def do(self, *faults: dict, want: int, names: tuple[str, ...] = (), **more: object) -> str:
        d = {"build": ["gcc", "-O2", "-shared", "-fPIC", "-o", "{out}", "{src}"], "code": ["objdump", "-d", "{out}"], "library": "libscale.so",
             "test": [sys.executable, "{dir}/check.py", "{folder}"], "faults": list(faults)} | more
        d = {k: v for k, v in d.items() if v is not None}
        (self.home / "faults.json").write_text(json.dumps(d))
        r = subprocess.run([sys.executable, TOOL, str(self.home / "faults.json"), str(self.home / "out"), *names], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, want, r.stdout + r.stderr)
        return r.stdout

    def test_a_fault_that_the_test_sees(self) -> None:
        said = self.do(LAST_ROW, want=0)
        self.assertRegex(said, r"(?m)^held +the good one")
        self.assertRegex(said, r"(?m)^caught +last-row: the last row is not stored: FAIL 7 of 28 wrong, first at row 3, column 0$")

    def test_a_fault_that_the_test_does_not_see(self) -> None:
        said = self.do(LAST_ROW, LAST_COLUMN, want=1)
        self.assertRegex(said, r"(?m)^caught +last-row")
        self.assertRegex(said, r"(?m)^MISSED +last-column: the last column is not stored")

    def test_the_good_one_must_pass_first(self) -> None:
        (self.home / "check.py").write_text(TEST.replace("3 * (i + 1)", "4 * (i + 1)"))
        said = self.do(LAST_ROW, want=1)
        self.assertRegex(said, r"(?m)^WRONG +the good one \(scale\.c, card\): FAIL 28 of 28 wrong")
        self.assertNotIn("caught", said, "a test that finds a fault in everything has found none")

    def test_a_test_that_fell_over_has_caught_nothing(self) -> None:
        """A crash, an exception and a word of the door (75: no card is free) are no wrong value."""
        self.assertRegex(self.do(NOWHERE, want=3, test_cpu=[sys.executable, "{dir}/check.py", "{folder}"]), r"(?m)^NOT TRIED +nowhere: .+: it ended with -11")
        (self.home / "check.py").write_text(TEST.replace('print("some words before it")', "gone()"))
        self.assertRegex(self.do(LAST_ROW, want=3), r"(?m)^NOT TRIED +last-row: .+NameError: name 'gone' is not defined")
        (self.home / "check.py").write_text(TEST.replace("sys.exit(1)", "sys.exit(75)"))
        self.assertRegex(self.do(LAST_ROW, want=3), r"(?m)^NOT TRIED +last-row: .+; it ended with 75$")

    def test_other_ways_to_say_wrong(self) -> None:
        """An assertion of Python, and the 101 with which a test of Rust ends."""
        (self.home / "check.py").write_text(TEST.replace("if wrong:", 'assert not wrong, f"{len(wrong)} rows differ"\nif wrong:'))
        self.assertRegex(self.do(LAST_ROW, want=0), r"(?m)^caught +last-row: .+AssertionError: 7 rows differ")
        (self.home / "check.py").write_text(TEST.replace("sys.exit(1)", "sys.exit(101)"))
        self.do(LAST_ROW, want=3)
        self.do(LAST_ROW, want=0, wrong=101)

    def test_what_must_not_run_on_a_card_never_meets_its_test(self) -> None:
        said = self.do(LAST_ROW, NOWHERE, want=3)
        self.assertRegex(said, r"(?m)^NOT TRIED +nowhere: .+never on a card, and there is no `test_cpu`")
        self.do(LAST_ROW, NOWHERE, want=0, names=("last-row",))

    def test_a_form_that_needs_no_compiler(self) -> None:
        """The loops of a kernel written down in Python: the broken copy itself is tried."""
        (self.home / "loops.py").write_text("def scale(given, by):\n    return [x * by for x in given]\n")
        (self.home / "check.py").write_text("import runpy, sys\nif runpy.run_path(sys.argv[1])['scale']([1, 2, 3], 3) != [3, 6, 9]:\n    sys.exit(1)\n")
        said = self.do({"name": "last", "file": "loops.py", "what": "the last number is left out", "where": "cpu", "old": "in given]", "new": "in given[:-1]]"}, want=0,
                       build=None, code=None, test=None, test_cpu=[sys.executable, "{dir}/check.py", "{src}"])
        self.assertRegex(said, r"(?m)^caught +last: ")

    def test_without_a_test_it_only_builds(self) -> None:
        said = self.do(LAST_ROW, want=0, test=None)
        self.assertNotRegex(said, "held|caught")
        self.assertTrue((self.home / "out/last-row/libscale.so").exists())


if __name__ == "__main__":
    unittest.main()
