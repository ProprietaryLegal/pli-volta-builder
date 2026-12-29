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
        ref = self.buffer(f"{name}.ref", *reference, code=code)
        cand, again = (self.buffer(f"{name}.{end}", *(new or reference), code=code) for end in ("new", "again"))
        half = tuple(x // 2 if code == "i" else x / 2 for x in reference)
        return {"case": name, "reference": ref, "candidate": cand, "repeats": [again], "mutants": {"half of it": self.buffer(f"{name}.half", *half, code=code)}} | more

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

    def test_nan_among_zeros_is_an_empty_reference_too(self) -> None:
        self.judged(3, "all zero", cases=[self.case("holes", (NAN, 0.0, 0.0, 0.0), inputs="special", mutants={"other numbers": self.buffer("other.numbers", *self.A)})])
        # NaN everywhere can be the right answer to an input with NaN in it, and a kernel that gives numbers is caught.
        nothing_but = self.case("sunk", (NAN, NAN), inputs="special", mutants={"NaN made into a number": self.buffer("sunk.number", 0.0, 1.0)})
        self.judged(0, "KERNEL PASS", cases=[nothing_but])

    def test_whole_numbers_are_exact_whatever_the_rule_allows(self) -> None:
        routes = (7, 3, 61, 12, 40, 5)
        self.judged(0, "KERNEL PASS", cases=[self.case("routes", routes, code="i", dtype="i32")], options="--rtol 1 --atol-rms 1")
        self.judged(1, "2 of 6 wrong", "first at row 0, column 0: 3 for 7", cases=[self.case("routes", routes, new=(3, 7, 61, 12, 40, 5), code="i", dtype="i32", width=6)], options="--rtol 1 --atol-rms 1")

    def test_before_a_delivery_all_three_kinds_are_asked_for(self) -> None:
        one, two = self.case("one", self.A), self.case("two", self.B)
        self.judged(3, "no case has real inputs", "no case ran after another", "no case is unseen", cases=[one, two], options="--rtol 0 --atol-rms 0.01 --final")
        whole = [one | {"inputs": "real"}, two | {"inputs": "drawn", "after": "one", "unseen": True}]
        self.judged(0, "2 cases: 1 with real inputs, 1 after another in the same buffers, 1 unseen", cases=whole, options="--rtol 0 --atol-rms 0.01 --final")

    def test_a_broken_kernel_that_did_not_run_shows_nothing(self) -> None:
        for name, numbers in (("nothing.bin", ()), ("cut.bin", (1.5, 2.0))):
            with self.subTest(name):
                self.judged(3, f"mutant 'last row dropped' gave {len(numbers)} values where the reference has 4", cases=[self.case("one", self.A, mutants={"last row dropped": self.buffer(name, *numbers)})])

    def test_a_file_held_against_itself_shows_nothing(self) -> None:
        one = self.case("one", self.A)
        self.judged(3, "reference and candidate are the same file, one.ref", cases=[one | {"candidate": "one.ref"}])
        self.judged(3, "candidate and repeat 1 are the same file, ./one.new", cases=[one | {"repeats": ["./one.new"]}])
        self.judged(3, "repeat 1 and repeat 2 are the same file, one.again", cases=[one | {"repeats": ["one.again", "one.again"]}])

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
        for output in ("two.new", "two.again"):                                                   # what the new kernel writes may change
            self.buffer(output, 9, 9, 9, 9)
        self.says(1, cases=[one, two], options="CASES.json")
        self.buffer("two.ref", 9, 9, 9, 9)                                                        # its reference may not
        self.says(3, "'two': its reference has changed", options="CASES.json")

    def test_what_the_frozen_list_says_of_a_case_stays_too(self) -> None:
        """Each of these once turned a FAIL or an INCONCLUSIVE into a PASS, with not one file touched."""
        def frozen(case: Case, without: Case, want: int, *words: str) -> None:
            (self.home / "CASES.frozen.json").unlink(missing_ok=True)
            first = self.case("first", self.A)
            self.says(0, "FROZEN: 2 cases", cases=[first, case], options="freeze CASES.json --rtol 0.01 --atol-rms 0.05")
            self.says(want, options="CASES.json")
            self.says(3, *words, cases=[first, without], options="CASES.json")
        routes = self.case("routes", (7, 3, 61, 12, 40, 5), new=(7, 3, 61, 12, 40, 6), code="i", dtype="i32")     # one wrong route, small beside the others
        frozen(routes, {k: v for k, v in routes.items() if k != "dtype"}, 1, "'routes': its dtype has changed")
        kept = self.case("kept", (3.001, 4.0, 0.0, 0.0), after="first")
        frozen(kept, {k: v for k, v in kept.items() if k != "after"}, 3, "'kept': its after has changed")
        half = self.case("half", self.A, new=(1.5, 2.0, 0.0, 0.0))
        frozen(half, half | {"reference": "half.half", "mutants": {"half of it": "half.ref"}}, 1, "'half': its reference has changed", "'half': its mutant 'half of it' has changed")
        drawn = self.case("drawn", self.B, inputs="drawn")
        frozen(drawn, drawn | {"inputs": "real", "unseen": True}, 0, "'drawn': its inputs has changed", "'drawn': its unseen has changed")

    def test_a_frozen_case_may_get_another_broken_kernel(self) -> None:
        one = self.case("one", self.A)
        self.says(0, cases=[one], options="freeze CASES.json --bitwise")
        more = one | {"mutants": {**one["mutants"], "first row twice": self.buffer("one.twice", 3, 3, 0, 0)}, "width": 2}     # type: ignore[dict-item]
        self.says(0, "mutant 'first row twice': caught by 1", cases=[more], options="CASES.json")

    def test_a_list_that_can_show_nothing_is_not_frozen(self) -> None:
        one = self.case("one", self.A)
        for cases, words in (([], "no cases"), ([one, one], "two cases are called 'one'")):
            with self.subTest(words):
                self.says(3, "NOT FROZEN", words, cases=cases, options="freeze CASES.json --bitwise")
                self.assertFalse((self.home / "CASES.frozen.json").exists())

    def test_nobody_freezes_over_a_frozen_list(self) -> None:
        self.says(0, cases=[self.case("one", self.A)], options="freeze CASES.json --bitwise")
        self.says(3, "is frozen already", options="freeze CASES.json --rtol 0 --atol-rms 4")
        self.says(3, "another rule", options="CASES.json --rtol 0 --atol-rms 4")


if __name__ == "__main__":
    unittest.main()
