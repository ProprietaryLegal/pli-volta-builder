#!/usr/bin/env python3
"""kernel_judge.py as a builder starts it: buffers in files, one command. What wrong kernels of others have got away with is tried here:
an answer kept from the input before, NaN turned into a number, another expert's number, a reference that somebody changed."""
from __future__ import annotations

import json
import math
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

JUDGE = str(Path(__file__).resolve().parents[1] / "scripts/kernel_judge.py")
NAN, INF = math.nan, math.inf
Case = dict[str, object]


class KernelJudge(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name)

    def buffer(self, name: str, *values: float, code: str = "f") -> str:
        (self.home / name).write_bytes(struct.pack(f"<{len(values)}{code}", *values))
        return name

    def case(self, name: str, reference: tuple[float, ...], new: tuple[float, ...] | None = None, code: str = "f", **more: object) -> Case:
        """A case whose kernel is right unless `new` says otherwise, with one broken kernel that gives half of every number."""
        ref, cand = self.buffer(f"{name}.ref", *reference, code=code), self.buffer(f"{name}.new", *(new or reference), code=code)
        half = tuple(x // 2 if code == "i" else x / 2 for x in reference)
        return {"case": name, "reference": ref, "candidate": cand, "repeats": [cand], "mutants": {"half of it": self.buffer(f"{name}.half", *half, code=code)}} | more

    def says(self, want: int, *words: str, cases: list[Case] | None = None, options: str = "--rtol 0 --atol-rms 0.01") -> str:
        if cases is not None:
            (self.home / "CASES.json").write_text(json.dumps(cases))
        r = subprocess.run([sys.executable, JUDGE, *options.split()], cwd=self.home, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, want, r.stdout + r.stderr)
        for w in words:
            self.assertIn(w, r.stdout)
        return r.stdout

    def judged(self, want: int, *words: str, cases: list[Case], options: str = "--rtol 0 --atol-rms 0.01") -> str:
        return self.says(want, *words, cases=cases, options=f"CASES.json {options}")

    # Reference 3, 4, 0, 0: rms 2.5, so the limit is 0.025. The other input's answer is 0, 0, 3, 4.
    A, B = (3.0, 4.0, 0.0, 0.0), (0.0, 0.0, 3.0, 4.0)

    def test_a_list_of_before_still_passes_and_says_what_nobody_looked_at(self) -> None:
        out = self.judged(0, "not looked at", "real", "same buffers", cases=[self.case("one", self.A)])
        self.assertEqual(out.splitlines()[-1], "KERNEL PASS")

    def test_an_answer_kept_from_the_input_before_is_called_by_its_name(self) -> None:
        self.judged(1, "It is the answer of 'one'", cases=[self.case("one", self.A), self.case("two", self.B, new=self.A, after="one")])

    def test_two_inputs_with_the_same_answer_cannot_show_a_kept_one(self) -> None:
        near = (3.001, 4.0, 0.0, 0.0)
        self.judged(3, "an answer kept from 'one' would pass", cases=[self.case("one", self.A), self.case("two", near, after="one")])

    def test_after_a_case_that_is_not_there(self) -> None:
        self.judged(3, "no case is called 'seven'", cases=[self.case("two", self.B, after="seven")])

    def test_nan_and_infinity_are_named_with_their_place(self) -> None:
        self.judged(1, "1 NaN where the reference has a number, 1 -Inf where", "first at row 1, column 1", cases=[self.case("one", (*self.A, *self.B), new=(3, 4, 0, 0, 0, NAN, -INF, 4), width=4)])

    def test_an_input_with_nan_keeps_it_where_it_belongs(self) -> None:
        ref = (3.0, NAN, INF, 4.0)
        right = {"inputs": "special"}
        self.judged(0, "KERNEL PASS", cases=[self.case("holes", ref, **right)])
        self.judged(1, "1 number where the reference has NaN", cases=[self.case("holes", ref, new=(3.0, 0.0, INF, 4.0), **right)])
        self.judged(1, "1 -Inf where the reference has +Inf", cases=[self.case("holes", ref, new=(3.0, NAN, -INF, 4.0), **right)])
        self.judged(3, "not finite", cases=[self.case("holes", ref)])   # nobody said that it should be so

    def test_whole_numbers_are_exact_whatever_the_rule_allows(self) -> None:
        routes = (7, 3, 61, 12, 40, 5)
        self.judged(0, "KERNEL PASS", cases=[self.case("routes", routes, code="i", dtype="i32")], options="--rtol 1 --atol-rms 1")
        self.judged(1, "2 of 6 wrong", "first at row 0, column 0: 3 for 7", cases=[self.case("routes", routes, new=(3, 7, 61, 12, 40, 5), code="i", dtype="i32", width=6)], options="--rtol 1 --atol-rms 1")

    def test_before_a_delivery_all_three_kinds_are_asked_for(self) -> None:
        one, two = self.case("one", self.A), self.case("two", self.B)
        self.judged(3, "no case has real inputs", "no case ran after another", "no case is unseen", cases=[one, two], options="--rtol 0 --atol-rms 0.01 --final")
        whole = [one | {"inputs": "real"}, two | {"inputs": "drawn", "after": "one", "unseen": True}]
        self.judged(0, "2 cases: 1 with real inputs, 1 after another in the same buffers, 1 unseen", cases=whole, options="--rtol 0 --atol-rms 0.01 --final")

    def test_a_misspelled_word_is_no_pass(self) -> None:
        self.judged(3, "'unsen' is not a field", cases=[self.case("one", self.A, unsen=True)])
        self.judged(3, "inputs is 'reel'", cases=[self.case("one", self.A, inputs="reel")])

    def test_what_is_frozen_stays(self) -> None:
        one, two = self.case("one", self.A), self.case("two", self.B)
        self.says(0, "FROZEN: 2 cases", cases=[one, two], options="freeze CASES.json --rtol 0 --atol-rms 0.01")
        self.says(0, "KERNEL PASS", "frozen", options="CASES.json")                              # the rule stands in the frozen list
        self.says(3, "another rule", options="CASES.json --rtol 0 --atol-rms 4")                   # and nobody loosens it on the command line
        self.says(0, "3 cases", cases=[one, two, self.case("three", self.A)], options="CASES.json")   # a case more is welcome
        self.says(3, "'two' is gone", cases=[one], options="CASES.json")
        self.buffer("two.new", 9, 9, 9, 9)                                                        # a new kernel's output may change
        self.says(1, cases=[one, two], options="CASES.json")
        self.buffer("two.ref", 9, 9, 9, 9)                                                        # its reference may not
        self.says(3, "'two': two.ref has changed", options="CASES.json")

    def test_nobody_freezes_over_a_frozen_list(self) -> None:
        self.says(0, cases=[self.case("one", self.A)], options="freeze CASES.json --bitwise")
        self.says(3, "is frozen already", options="freeze CASES.json --rtol 0 --atol-rms 4")
        self.says(3, "another rule", options="CASES.json --rtol 0 --atol-rms 4")


if __name__ == "__main__":
    unittest.main()
