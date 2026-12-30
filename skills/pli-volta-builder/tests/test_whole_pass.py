#!/usr/bin/env python3
"""whole_pass.py as it is started, on a stretch of a real recording (recorded_pass.sql) and on passes whose times are written here, so that every
figure it must give can be worked out by hand beside it."""
from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = str(HERE.parent / "scripts/whole_pass.py")
Launch = tuple[int, float, float, str]          # card, start and end in microseconds, program ("copy" for a copy)


class WholePass(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name)

    def recording(self, name: str, launches: list[Launch], shapes: dict[str, tuple[int, int, int, int]] | None = None, processes: tuple[int, ...] = (4711,)) -> str:
        """A recording in the form that nsys writes; its tables are taken from the real one. Shape: blocks, threads a block, registers a thread, shared memory.
        The launches belong to these processes by turns; nsys keeps a process's number in bits 24 to 47 of globalPid."""
        db = sqlite3.connect(self.home / name)
        db.executescript("\n".join(line for line in (HERE / "recorded_pass.sql").read_text().splitlines() if line.startswith("CREATE")))
        names = sorted({n for *_, n in launches})
        db.executemany("insert into StringIds values(?,?)", [(i, f"void {n}<(int)8>(const uint4 *, unsigned int)") for i, n in enumerate(names)])
        for i, (card, start, end, n) in enumerate(launches):
            at = (round(start * 1000), round(end * 1000), card, (1 << 48) + (processes[i % len(processes)] << 24))
            if n == "copy":
                db.execute("insert into CUPTI_ACTIVITY_KIND_MEMCPY(start,end,deviceId,globalPid,contextId,streamId,bytes,copyKind) values(?,?,?,?,1,7,4096,1)", at)
            else:
                into = "start,end,deviceId,globalPid,contextId,streamId,demangledName,shortName,registersPerThread,gridX,gridY,gridZ,blockX,blockY,blockZ,staticSharedMemory,dynamicSharedMemory,localMemoryPerThread,localMemoryTotal,gridId"
                blocks, threads, registers, shared = (shapes or {}).get(n, (160, 256, 64, 0))
                db.execute(f"insert into CUPTI_ACTIVITY_KIND_KERNEL({into}) values(?,?,?,?,1,7,?,?,?,?,1,1,?,1,1,?,0,0,0,0)", (*at, names.index(n), names.index(n), registers, blocks, threads, shared))
        db.commit()
        db.close()
        return name

    def says(self, want: int, *argv: str) -> str:
        r = subprocess.run([sys.executable, TOOL, *argv], cwd=self.home, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, want, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def row(self, text: str, first: str) -> list[str]:
        """The words of the one line that begins with this."""
        rows = [line.split() for line in text.splitlines() if line.split()[: len(first.split())] == first.split()]
        self.assertEqual(len(rows), 1, f"{first!r} begins {len(rows)} lines of\n{text}")
        return rows[0]

    # A pass before, then 2 ms of nothing, then the pass that counts. Card 0 stands for 10 us before its second `product`; `norm` and the copy
    # overlap by 5. Card 1 works longer and waits less.
    PASS: list[Launch] = [
        (0, 0, 500, "product"), (1, 0, 500, "product"),
        (0, 2500, 2600, "product"), (0, 2610, 2710, "product"), (0, 2710, 2730, "norm"), (0, 2725, 2760, "copy"), (0, 2760, 2800, "meet"),
        (1, 2500, 2620, "product"), (1, 2626, 2746, "product"), (1, 2746, 2770, "norm"), (1, 2770, 2800, "meet"),
    ]

    def test_the_last_pass_card_by_card(self) -> None:
        text = self.says(0, self.recording("a.sqlite", self.PASS), "--waits", "meet")
        self.assertIn("pass of 0.300 ms on 2 cards", text)                       # 2500 to 2800 us
        # card 0: programs 100 + 100 + 20 + 40 = 260, the copy alone from 2730 to 2760 = 30, nothing runs for 10, waiting 40, five launches with the copy
        self.assertEqual(self.row(text, "0")[1:], ["0.260", "0.030", "0.010", "0.040", "5"])
        # card 1: 120 + 120 + 24 + 30 = 294, no copy, nothing for 6, waiting 30
        self.assertEqual(self.row(text, "1")[1:], ["0.294", "0.000", "0.006", "0.030", "4"])
        self.assertIn("card 1 waits least", text)

    def test_what_could_be_saved_is_ranked(self) -> None:
        """The table is the mean of the cards. `product`: 200 and 240 us, 220 in the middle, and 8 of nothing before it. 8.96e9 multiply-adds take a card of 80
        SMs with 512 a clock at 1,400 MHz 8.96e9 / (80 * 512 * 1.4e9) = 156.25 us. So 220 + 8 - 156.25 = 71.75 could be saved, and it is at 71 %."""
        rec = self.recording("a.sqlite", self.PASS)
        (self.home / "work.json").write_text(json.dumps({"card": {"sms": 80, "mhz": 1400, "read_gb_s": 868}, "programs": {"product": {"multiply_adds": 8.96e9, "bytes": 1e6}, "norm": {"bytes": 8.68e6}}}))
        text = self.says(0, rec, "--work", "work.json", "--waits", "meet")
        self.assertEqual(self.row(text, "product<8>")[1:], ["2", "0.220", "0.008", "0.156", "71", "%", "0.072", "2.0", "by", "4"])
        # norm: 20 and 24 us; 8.68 MB at 868 GB/s take 10 us; the copy that overlaps it is no program and takes nothing from it: 22 - 10 = 12
        self.assertEqual(self.row(text, "norm<8>")[1:], ["1", "0.022", "0.000", "0.010", "45", "%", "0.012", "2.0", "by", "4"])
        self.assertLess(text.index("\nproduct"), text.index("\nnorm"))
        self.assertNotIn("\nmeet", text.split("no limit was given")[0])             # what waits has no limit of its own and is not ranked
        self.assertIn("meet", self.says(0, rec, "--work", "work.json").split("no limit was given")[1])     # without --waits it is a program like any other

    def limited(self, recording: str, want: int, *more: str, **megabytes: float) -> str:
        """What the tool says when these programs have to read so many MB and the card reads 868 of them in a millisecond."""
        (self.home / "work.json").write_text(json.dumps({"card": {"sms": 80, "mhz": 1400, "read_gb_s": 868}, "programs": {n: {"bytes": mb * 1e6} for n, mb in megabytes.items()}}))
        return self.says(want, recording, "--work", "work.json", *more)

    def test_a_program_on_one_of_the_cards(self) -> None:
        """Four cards, the stages of a pipeline. `layer` runs on each for 20 ms and could take 10. `head` runs on the last alone for 10 ms and could take 2.5: a
        quarter of what the card allows, and 7.5 ms to save there. In the mean of four cards: 2.5 ms, of them 0.625 needed, 1.875 to save."""
        rec = self.recording("a.sqlite", [(c, 0, 20000, "layer") for c in range(4)] + [(3, 20000, 30000, "head")])
        text = self.limited(rec, 0, layer=8680, head=2170)
        self.assertEqual(self.row(text, "head<8>")[1:8], ["0.2", "2.500", "0.000", "0.625", "25", "%", "1.875"])
        self.assertEqual(self.row(text, "layer<8>")[1:8], ["1", "20.000", "0.000", "10.000", "50", "%", "10.000"])
        self.assertRegex(text, r"(?m)^head<8>: on 1 of the 4 cards only\. There it takes 10\.000 ms, and 7\.500 could be saved")
        self.assertNotIn("layer<8>: on", text)
        # 10.416 GB take one card 12 ms; that it says 10 must be seen also when three cards have nothing to do with it
        self.assertIn("head<8>: faster than the card can be", self.limited(rec, 3, layer=8680, head=10416))

    def test_two_programs_side_by_side_against_their_limits(self) -> None:
        """Both run from 0 to 10 ms, so each is given 5 of them; but each was on the card for 10. `a` could take 6: that is 60 %, and nothing impossible."""
        rec = self.recording("a.sqlite", [(0, 0, 10000, "a"), (0, 0, 10000, "b"), (0, 10000, 12000, "c")])
        text = self.limited(rec, 0, a=5208)
        self.assertEqual(self.row(text, "a<8>")[1:8], ["1", "5.000", "0.000", "6.000", "60", "%", "-1.000"])
        self.assertRegex(text, r"(?m)^a<8>: beside others\. It was on the card for 10\.000 ms and was given 5\.000 of them")
        self.assertIn("a<8>: faster than the card can be", self.limited(rec, 3, a=9982))         # 11.5 ms of reading in 10

    def test_two_processes_that_both_say_card_0(self) -> None:
        """Seen in a recording of two processes, each shown one card of its own by CUDA_VISIBLE_DEVICES: both are written down as card 0, and nothing in the file
        says that these are two. Here each runs `layer` for 10 ms, at the same time. On cards of their own that is one launch of 10 ms on each; on one
        card it is two launches that share 10 ms. Neither may be guessed."""
        rec = self.recording("a.sqlite", [(0, 0, 10000, "layer"), (0, 0, 10000, "layer")], processes=(4712, 4711))
        said = self.says(3, rec)
        for word in ("INCONCLUSIVE", "2 processes", "card 0", "--processes own", "--processes same"):
            self.assertIn(word, said)
        own = self.says(0, rec, "--processes", "own")
        self.assertIn("pass of 10.000 ms on 2 cards", own)
        self.assertEqual([self.row(own, str(c))[1:] for c in (0, 1)], [["10.000", "0.000", "0.000", "0.000", "1"]] * 2)
        self.assertEqual(self.row(own, "layer<8>")[1:3], ["1", "10.000"])
        self.assertIn("card 0 is card 0 of process 4711, card 1 is card 0 of process 4712", own)
        same = self.says(0, rec, "--processes", "same")
        self.assertIn("pass of 10.000 ms on 1 card (", same)
        self.assertEqual(self.row(same, "layer<8>")[1:3], ["2", "10.000"])
        self.assertIn("INCONCLUSIVE", self.says(3, self.recording("one.sqlite", self.PASS), "--against", rec))
        # eight cards, a process for each, and each sees them all: nothing to ask
        self.assertIn("on 8 cards", self.says(0, self.recording("all.sqlite", [(c, 0, 10000, "layer") for c in range(8)], processes=tuple(range(4711, 4719)))))

    def test_a_launch_that_does_not_come_out_even(self) -> None:
        """Measured on a V100 with volta_probe's product, two blocks an SM at once: 480 blocks reach 66.7 % of the limit, 512 reach 54.2, 560 reach 58.4. 512 are
        3.2 rounds of 160 and take four: 3.2 / 4 = 80 % of the 66.7 are 53.4; 560 are 3.5 of four, 88 %, 58.4."""
        for blocks, an_sm, share in ((480, "6.0", None), (512, "6.4", "3.2 rounds"), (560, "7.0", "3.5 rounds")):
            with self.subTest(blocks):
                rec = self.recording(f"{blocks}.sqlite", [(0, 0, 100, "product"), (0, 100, 110, "norm")], {"product": (blocks, 128, 240, 33792)})
                (self.home / "work.json").write_text(json.dumps({"card": {"sms": 80, "mhz": 1400, "read_gb_s": 868}, "programs": {"product": {"bytes": 1e6}}}))
                text = self.says(0, rec, "--work", "work.json")
                self.assertEqual(self.row(text, "product<8>")[-3:], [an_sm, "by", "2"])
                self.assertEqual("rounds" in text, share is not None)
                self.assertIn(share or "", text)

    def test_two_programs_at_once_share_the_time(self) -> None:
        """a from 0 to 100, b from 50 to 150: 150 us of work in all, 75 each, not 200."""
        text = self.says(0, self.recording("a.sqlite", [(0, 0, 100, "a"), (0, 50, 150, "b")]))
        self.assertEqual(self.row(text, "0")[1:4], ["0.150", "0.000", "0.000"])
        self.assertEqual([self.row(text, f"{n}<8>")[2] for n in "ab"], ["0.075", "0.075"])

    def test_a_pass_that_no_pause_shows(self) -> None:
        """Three passes with 20 us between them: the pause is too short to be seen, so the program that begins a pass is named."""
        rec = self.recording("a.sqlite", [(0, p * 120 + a, p * 120 + b, n) for p in range(3) for a, b, n in ((0, 30, "first"), (30, 60, "first"), (60, 100, "last"))])
        self.assertIn("pass of 0.340 ms", self.says(0, rec))                        # 0 to 340: all three, and it says that nothing was cut off
        self.assertIn("the recording holds no pause of 1 ms", self.says(0, rec))
        self.assertIn("pass of 0.100 ms", self.says(0, rec, "--begins", "first"))   # 240 to 340; both launches of `first` belong to it
        self.assertIn("no program whose name holds 'fist'", self.says(2, rec, "--begins", "fist"))
        for which in ("1", "2", "3"):                                               # each of the three is 100 us long and begins with two launches of `first`
            text = self.says(0, rec, "--begins", "first", "--pass", which)
            self.assertIn("pass of 0.100 ms", text, f"--pass {which}")
            self.assertEqual((self.row(text, "first<8>")[1], self.row(text, "last<8>")[1]), ("2", "1"), f"--pass {which}")

    def test_a_pass_before_the_last_on_cards_that_do_not_begin_together(self) -> None:
        """Card 1 begins 10 us after card 0, in each of two passes of 100 us; the first of them ends where card 0 begins the second."""
        rec = self.recording("a.sqlite", [(c, p * 120 + 10 * c + a, p * 120 + 10 * c + b, n) for p in range(2) for c in range(2) for a, b, n in ((0, 30, "first"), (30, 60, "first"), (60, 100, "last"))])
        self.assertIn("pass of 0.110 ms on 2 cards", self.says(0, rec, "--begins", "first", "--pass", "2"))

    def test_old_and_new(self) -> None:
        """The new product saves 30 us, and `norm`, which nobody touched, takes 12 more: the pass gains 18."""
        old = self.recording("old.sqlite", [(0, 0, 100, "product"), (0, 100, 140, "norm")])
        new = self.recording("new.sqlite", [(0, 0, 70, "product"), (0, 70, 122, "norm")])
        text = self.says(0, new, "--against", old)
        self.assertIn("0.140 ms before, 0.122 ms now", text)
        self.assertEqual(self.row(text, "product<8>")[1:], ["1", "0.100", "1", "0.070", "-0.030"])
        self.assertEqual(self.row(text, "norm<8>")[1:], ["1", "0.040", "1", "0.052", "+0.012"])

    def test_the_real_recording(self) -> None:
        """From its lines: 5463635493 to 5467743012 ns; the programs 2,786,559 + 1,243,296 + 1,568; copies and memory set alone 1,312 + 1,664 + 2,112 + 1,760 +
        1,472 + 1,472. A copy of 1 GB reads and writes 2^31 bytes: at 868.4 GB/s 2.473 ms. The read: 1,243,296 and 3,648 of nothing before it, less 2^30 bytes
        at 868.4 GB/s = 1,236,460: 10,484 ns could be saved."""
        db = sqlite3.connect(self.home / "real.sqlite")
        db.executescript((HERE / "recorded_pass.sql").read_text())
        db.close()
        (self.home / "work.json").write_text(json.dumps({"card": {"sms": 80, "mhz": 1530, "read_gb_s": 868.4}, "programs": {"copy_rows": {"bytes": 2 ** 31}, "read_rows": {"bytes": 2 ** 30}}}))
        text = self.says(0, "real.sqlite", "--work", "work.json", "--unrecorded", "4.0")
        self.assertIn("pass of 4.108 ms on 1 card", text)
        self.assertEqual(self.row(text, "0")[1:], ["4.031", "0.010", "0.066", "0.000", "9"])
        self.assertEqual(self.row(text, "copy_rows")[1:], ["1", "2.787", "0.000", "2.473", "89", "%", "0.314", "2.0", "by", "2"])
        self.assertEqual(self.row(text, "read_rows<0>")[1:], ["1", "1.243", "0.004", "1.236", "99", "%", "0.010", "2.0", "by", "2"])
        self.assertIn("the recorder itself takes 2.7 %", text)                      # 4.1075 / 4.0

    def test_names_as_a_reader_wants_them(self) -> None:
        """What nsys writes for templates, for programs without a name of their own space, and for a value of an enumeration."""
        sys.path.insert(0, str(Path(TOOL).parent))
        from whole_pass import short
        for long, want in (("void read_rows<(int)0>(const uint4 *, unsigned int)", "read_rows<0>"), ("fill(uint4 *)", "fill"), ("void engine::<unnamed>::send<engine::<unnamed>::Heads>(int)", "engine::send<engine::Heads>"),
                           ("void links::(anonymous namespace)::exchange<(links::(anonymous namespace)::Job)1, (int)4>(int, float)", "links::exchange<1,4>"), ("void mix<float (*)(int), (int)-1>()", "mix<float(*)(int),-1>")):
            self.assertEqual(short(long), want)

    def test_every_launch_in_its_order(self) -> None:
        lines = self.says(0, self.recording("a.sqlite", self.PASS), "--list", "0").splitlines()
        self.assertEqual([line.split()[:3] for line in lines if line.split()[-1:] in (["product<8>"], ["norm<8>"], ["meet<8>"])],
                         [["0.000", "0.000", "0.100"], ["0.110", "0.010", "0.100"], ["0.210", "0.000", "0.020"], ["0.260", "0.000", "0.040"]])

    def test_what_shows_nothing_is_no_pass(self) -> None:
        rec = self.recording("a.sqlite", self.PASS)
        empty = self.recording("empty.sqlite", [])
        self.assertIn("INCONCLUSIVE: no program ran", self.says(3, empty))
        (self.home / "work.json").write_text(json.dumps({"card": {"sms": 80, "mhz": 1400, "read_gb_s": 868}, "programs": {"prodct": {"bytes": 1}}}))
        self.assertIn("'prodct' is in the name of no program of this pass", self.says(2, rec, "--work", "work.json"))
        self.assertIn("'meeting' (--waits) is in the name of no program", self.says(2, rec, "--waits", "meeting"))
        # 1e12 multiply-adds take 17 ms: a program of 0.22 that is said to have done them has been given the wrong figure
        (self.home / "work.json").write_text(json.dumps({"card": {"sms": 80, "mhz": 1400, "read_gb_s": 868}, "programs": {"product": {"multiply_adds": 1e12}}}))
        self.assertIn("faster than the card can be", self.says(3, rec, "--work", "work.json"))
        # a recording that sees a recorded graph as one block shows no program in it
        db = sqlite3.connect(self.home / "graph.sqlite")
        db.executescript("create table StringIds(id integer primary key, value text); create table CUPTI_ACTIVITY_KIND_GRAPH_TRACE(start, end, deviceId, graphId); insert into CUPTI_ACTIVITY_KIND_GRAPH_TRACE values(0, 1000, 0, 1);")
        db.close()
        self.assertIn("--cuda-graph-trace=node", self.says(3, "graph.sqlite"))


if __name__ == "__main__":
    unittest.main()
