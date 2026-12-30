#!/usr/bin/env python3
"""CPU test of scripts/cards.py with a pretended machine: six cards on two boards, an nvidia-smi and a kernel log made of files.
Every expectation is what the head of cards.py promises, checked from outside: exit codes, the ledger, who ran beside whom.
The tests wait for events and not for seconds: on a full machine a program can need seconds to start."""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
CARDS = HERE.parent / "scripts/cards.py"

SMI = r'''#!/usr/bin/env python3
import sys
from pathlib import Path
F = Path(__file__).parent
if sys.argv[1:3] == ["topo", "-m"]:
    print((F / "topo").read_text()); sys.exit()
q = next(a for a in sys.argv if a.startswith("--query")).split("=")
read = lambda name, i, other: (F / f"{name}-{i}").read_text().strip() if (F / f"{name}-{i}").exists() else other
if q[0] == "--query-compute-apps":
    for i in range(6):
        for pid in read("pids", i, "").split():
            if Path(f"/proc/{pid}").exists():
                print(f"{pid}, 00000000:{16 + i:02X}:00.0")
    sys.exit()
only = sys.argv[sys.argv.index("-i") + 1].split(",") if "-i" in sys.argv else map(str, range(6))
for i in map(int, only):
    pids = [p for p in read("pids", i, "").split() if Path(f"/proc/{p}").exists() and Path(f"/proc/{p}/stat").read_text().split(")")[1].split()[0] != "Z"]
    say = {"index": i, "pci.bus_id": f"00000000:{16 + i:02X}:00.0", "memory.used": 900 if pids else read("used", i, "0"), "temperature.gpu": read("heat", i, "40"),
           "retired_pages.double_bit.count": read("retired", i, "0"), "retired_pages.pending": "No", "pcie.link.width.current": read("width", i, "16"), "ecc.errors.uncorrected.volatile.device_memory": read("ecc", i, "0")}
    print(", ".join(str(say.get(name, 0)) for name in q[1].split(",")))
'''
# What sudo leaves of the environment on an ordinary machine: nothing, and a PATH of its own in which no CUDA lies (here a folder with two programs).
SUDO = r'''#!/bin/bash
while [[ $1 == -* ]]; do shift; done
exec env -i PATH="$(dirname "$0")/roots" HOME=/root "$@"
'''
# A pretended test: says it is on its cards, notes when it began and ended, may leave a child behind or write an Xid line. It runs for so many
# seconds, or until a file of the given name is there.
PROGRAM = r'''#!/usr/bin/env python3
import os, subprocess, sys, time
from pathlib import Path
F, name, until = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
how = sys.argv[4] if len(sys.argv) > 4 else ""
cards = [c for c in os.environ["CARDS"].split(",") if c]
for c in cards:
    with (F / f"pids-{c}").open("a") as f: f.write(f"{os.getpid()} ")
note = lambda what: open(F / "story", "a").write(f"{time.time():.3f} {what} {name} {','.join(cards)}\n")
note("begins")
print("visible", os.environ["CUDA_VISIBLE_DEVICES"], os.environ["CUDA_DEVICE_ORDER"], flush=True)
if how in ("leaves", "orphans"):     # an orphan's own parent, a shell, is gone at once
    child = subprocess.Popen(["sleep", "300"], start_new_session=True).pid if how == "leaves" else int(subprocess.check_output(["sh", "-c", "setsid sleep 300 > /dev/null 2>&1 & echo $!"]))
    for c in cards:
        with (F / f"pids-{c}").open("a") as f: f.write(f"{child} ")
if how == "hot": (F / f"heat-{cards[0]}").write_text("83")
if how.startswith("xid"):
    with (F / "kernel.log").open("a") as f: f.write(f"2030-01-01T00:00:{time.time() % 60:09.6f} host kernel: NVRM: Xid (PCI:0000:{16 + int(cards[0]):02x}:00): {how[3:]}, pid={os.getpid()}, name=python\n")
if until.replace(".", "", 1).isdigit(): time.sleep(float(until))
else:
    last = time.time() + 240
    while not (F / until).exists() and time.time() < last: time.sleep(0.02)
note("ends")
sys.exit(7 if how == "fails" else 0)
'''
TOPO = "\n".join(["\t" + "\t".join(f"GPU{i}" for i in range(6)) + "\tCPU Affinity"] +
                 [f"GPU{i}\t" + "\t".join(" X " if i == j else "NV2" if i // 4 == j // 4 else "SYS" for j in range(6)) + "\t0-7" for i in range(6)])


class Door(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.f = Path(self.tmp.name)
        for name, text in (("nvidia-smi", SMI), ("program.py", PROGRAM)):
            (self.f / name).write_text(text)
            (self.f / name).chmod(0o755)
        (self.f / "topo").write_text(TOPO)
        (self.f / "kernel.log").write_text("2030-01-01T00:00:00 host kernel: Linux starts\n")
        self.env = {**os.environ, "VOLTA_CAMPAIGN": str(self.f / "campaign.json"), "USER": "tester", "LOGNAME": "tester"}
        r = self.do("setup", str(self.f / "campaign.json"), "--state", str(self.f / "state"), "--nvidia-smi", str(self.f / "nvidia-smi"), "--kernel-log", f"cat {self.f / 'kernel.log'}")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.change(builds=["main", "second"], longest_s={"main": 290, "second": 290}, fast=[4, 5], drain_s=0.2)

    def tearDown(self):
        self.tmp.cleanup()

    def change(self, **fields):
        d = json.loads((self.f / "campaign.json").read_text())
        d["cards"].update(fields)
        (self.f / "campaign.json").write_text(json.dumps(d))

    def do(self, *args, **more):
        return subprocess.run([sys.executable, str(CARDS), *args], capture_output=True, text=True, env=self.env, timeout=400, **more)

    def words(self, name, seconds, how="", cards="any", who="a", build="main", extra=()):
        return ["run", "--cards", cards, "--who", who, "--build", build, "--tag", name, *extra, "--", str(self.f / "program.py"), str(self.f), name, str(seconds), *([how] if how else [])]

    def start(self, *args, **more):
        return subprocess.Popen([sys.executable, str(CARDS), *self.words(*args, **more)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=self.env)

    def story(self):
        """name -> (began, ended or None, cards)"""
        out = {}
        for line in (self.f / "story").read_text().splitlines() if (self.f / "story").exists() else []:
            at, what, name, *cards = line.split(" ")
            began, ended, on = out.get(name, (None, None, ""))
            out[name] = (float(at), ended, cards[0]) if what == "begins" else (began, float(at), on)
        return out

    def until(self, what, so, seconds=240):
        end = time.time() + seconds
        while not so():
            self.assertLess(time.time(), end, f"{what}: not so after {seconds} s; {self.do('status').stdout}")
            time.sleep(0.05)

    def wait_for(self, name):
        self.until(f"{name} has begun", lambda: name in self.story())

    def lives(self, pid):
        try:
            return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
        except OSError:
            return False

    def in_line(self, me):
        self.until(f"{me} stands in line", lambda: f"waits    {me} " in self.do("status").stdout)

    def go(self, file="go"):
        (self.f / file).touch()

    def end(self, *some):
        for p in some:
            p.communicate(timeout=400)

    def order(self):
        """The tags in the order in which they were given their cards."""
        return [line.split("\t")[4].split(",")[0] for line in (self.f / "state/ledger.tsv").read_text().splitlines() if "\tUSING\t" in line]

    def test_setup_finds_the_boards(self):
        d = json.loads((self.f / "campaign.json").read_text())
        self.assertEqual(d["cards"]["boards"], {"A": [0, 1, 2, 3], "B": [4, 5]})

    def test_a_run_sees_only_its_card_and_hands_on_its_exit(self):
        r = self.do(*self.words("one", 0.1, "fails", cards="2"))
        self.assertEqual(r.returncode, 7, r.stdout)
        self.assertIn("visible 2 PCI_BUS_ID", r.stdout)
        ledger = (self.f / "state/ledger.tsv").read_text()
        self.assertIn("USING\t2\tmain/a\tone", ledger)
        self.assertIn("exit 7", ledger)

    def test_any_takes_a_slow_card_first_and_fast_a_fast_one(self):
        self.do(*self.words("slow", 0.1))
        self.do(*self.words("quick", 0.1, cards="fast"))
        self.assertEqual((self.story()["slow"][2], self.story()["quick"][2]), ("0", "4"))

    def test_one_of_several_in_the_order_that_was_given(self):
        """3/1 is card 3 or else card 1, never both; 2,3/0,1 is the one pair or the other."""
        self.assertEqual(self.do(*self.words("first", 0.1, cards="3/1")).returncode, 0)
        holds = self.start("holds", "go", cards="3", who="b")
        self.wait_for("holds")
        self.do(*self.words("second", 0.1, cards="3/1"))
        self.do(*self.words("pair", 0.1, cards="2,3/0,1", who="c"))
        self.go()
        self.end(holds)
        self.assertEqual([self.story()[n][2] for n in ("first", "second", "pair")], ["3", "1", "0,1"])
        for wrong, why in (("0,1/2", "the same number"), ("3/9", "no card 9")):
            r = self.do(*self.words("wrong", 0.1, cards=wrong))
            self.assertEqual(r.returncode, 2, r.stdout)
            self.assertIn(why, r.stdout)

    def test_a_later_build_leaves_the_cards_that_an_earlier_one_would_take(self):
        """The first build waits for 0 or 1; when 1 comes free, the second build, which came before it, does not get it."""
        zero, one = self.start("zero", "go-0", cards="0"), self.start("one", "go-1", cards="1", who="b")
        self.wait_for("zero"), self.wait_for("one")
        late = self.start("late", 0.1, cards="1", who="x", build="second")
        self.in_line("second/x")
        early = self.start("early", 0.1, cards="0/1", who="c")
        self.in_line("main/c")
        self.go("go-1")
        self.end(one, early, late)
        self.go("go-0")
        self.end(zero)
        self.assertEqual(self.order()[2:], ["early", "late"])

    def test_two_never_meet_on_one_card(self):
        many = [self.start(f"t{i}", 0.6, cards="4", who=f"w{i}") for i in range(3)]
        self.end(*many)
        self.assertEqual([p.returncode for p in many], [0, 0, 0])
        spans = sorted(v[:2] for v in self.story().values())
        for (_, end), (begin, _) in zip(spans, spans[1:]):
            self.assertLessEqual(end, begin)

    def test_a_builder_has_three_seats(self):
        many = [self.start(f"s{i}", "go") for i in range(4)]
        self.until("three of them run", lambda: len(self.story()) == 3)
        self.in_line("main/a")
        self.assertEqual(len(self.story()), 3)       # the fourth waits though three cards are free
        self.go()
        self.end(*many)
        self.assertEqual(len(self.story()), 4)

    def test_a_full_card_is_left_alone(self):
        (self.f / "used-0").write_text("5000")
        self.do(*self.words("there", 0.1))
        self.assertEqual(self.story()["there"][2], "1")

    def test_time_over_ends_it_with_everything_it_started(self):
        for kind, card in (("leaves", "1"), ("orphans", "2")):
            own = self.f / f"pids-{card}"
            for limit in (2, 8, 32, 128):       # its time can be over before a full machine has started it and its child
                own.write_text("")
                r = self.do(*self.words("long", "never", kind, cards=card, extra=("--seconds", str(limit), "--no-wait")))
                self.assertEqual(r.returncode, 124, r.stdout + r.stderr)
                if len(own.read_text().split()) == 2:
                    break
            self.assertEqual(len(own.read_text().split()), 2, "the program and its child were on the card")
            self.assertEqual([pid for pid in own.read_text().split() if self.lives(pid)], [], f"{kind}: a process is left; {r.stdout}")
            self.assertNotIn("until somebody has looked", r.stdout, kind)

    def test_what_a_run_leaves_on_the_card_is_ended(self):
        for kind, card in (("leaves", "1"), ("orphans", "2")):
            r = self.do(*self.words("left", 0.1, kind, cards=card, extra=("--no-wait",)))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("left 1 process(es) on the cards, ended now", r.stdout, kind)
            self.assertEqual([pid for pid in (self.f / f"pids-{card}").read_text().split() if self.lives(pid)], [], kind)

    def test_what_others_have_on_the_card_is_left_alone_and_the_card_goes_out(self):
        stranger = subprocess.Popen(["sleep", "300"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(stranger.wait)
        self.addCleanup(stranger.kill)
        beside = self.start("beside", "go", cards="1")
        self.wait_for("beside")
        with (self.f / "pids-1").open("a") as f:
            f.write(f"{stranger.pid} ")
        self.go()
        words = beside.communicate(timeout=400)[0]
        self.assertEqual(beside.returncode, 0, words)
        self.assertIn("out of the line until somebody has looked", words)
        self.assertTrue(self.lives(stranger.pid))
        self.assertIn(f"on it now: [{stranger.pid}]", self.do("status").stdout)

    def test_heat_stops_it(self):
        r = self.do(*self.words("hot", "never", "hot", cards="3"))
        self.assertEqual(r.returncode, 125, r.stdout)
        self.assertIn("card 3 at 83 C", r.stdout)

    def test_without_the_owners_word_an_xid_line_closes_the_door(self):
        r = self.do(*self.words("bad", 0.2, "xid43", cards="0"))
        self.assertEqual(r.returncode, 9)
        self.assertIn("the door is closed", r.stdout)
        r = self.do(*self.words("next", 0.1, cards="4", who="b"))
        self.assertEqual(r.returncode, 9)
        self.assertNotIn("next", self.story())
        self.do("open", "looked at it, go on")
        self.assertEqual(self.do(*self.words("later", 0.1, cards="4", who="b")).returncode, 0)

    def test_with_the_owners_word_only_the_program_is_out(self):
        self.change(owner_word_on_program_faults="2030-01-01: go on after our own tests' faults")
        self.assertEqual(self.do(*self.words("bad", 0.2, "xid31", cards="0")).returncode, 9)
        r = self.do(*self.words("again", 0.1, cards="1"))
        self.assertEqual(r.returncode, 9)
        self.assertIn("is out until its fault is found", r.stdout)
        self.assertEqual(self.do(*self.words("other", 0.1, cards="0", who="b")).returncode, 0)   # the card stays in the line
        self.assertEqual(self.do("back", "program", "main-a-program.py").returncode, 0)
        self.assertEqual(self.do(*self.words("mended", 0.1, cards="1")).returncode, 0)

    def test_what_the_owners_word_does_not_cover_closes_the_door(self):
        """The word is about a program's own fault on healthy cards. Another code, or a card that is ill behind it, is not that."""
        self.change(owner_word_on_program_faults="2030-01-01: go on after our own tests' faults")
        for name, how, ill in (("bad", "xid48", ""), ("ours", "xid43", "retired-1")):
            with self.subTest(name):
                if ill:
                    (self.f / ill).write_text("2")
                r = self.do(*self.words(name, 0.2, how, cards="0", who=name))
                self.assertEqual(r.returncode, 9)
                self.assertIn("the door is closed", r.stdout)
                self.assertEqual(self.do(*self.words(f"behind-{name}", 0.1, cards="4", who="b")).returncode, 9)
                self.assertNotIn(f"behind-{name}", self.story())
                self.do("open", "looked at it, go on")
                self.do("back", "card", "0")

    def test_a_card_that_is_ill_leaves_the_line_even_with_the_owners_word(self):
        self.change(owner_word_on_program_faults="2030-01-01: go on")
        self.do(*self.words("bad", 0.2, "xid48", cards="0"))
        self.do("open", "the others may go on")
        self.assertIn("OUT", self.do("status").stdout.splitlines()[1])
        (self.f / "retired-1").write_text("2")
        self.do(*self.words("where", 0.1, who="b"))
        self.assertEqual(self.story()["where"][2], "2")   # 0 made another code, 1 has a page retired since setup
        r = self.do("back", "card", "1")
        self.assertEqual(r.returncode, 9, r.stdout)
        self.assertIn("healthy --take", r.stdout)
        self.assertEqual([self.do("healthy", "--take").returncode, self.do("back", "card", "1").returncode], [0, 0])
        self.do(*self.words("again", 0.1, who="b", cards="1"))
        self.assertEqual(self.story()["again"][2], "1")

    def test_healthy_compares_with_the_first_day_and_changes_nothing(self):
        r = self.do("healthy")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("all 6 cards are as well as on", r.stdout)
        (self.f / "retired-2").write_text("1")
        for _ in range(2):      # asking twice does not make the ill card the new measure
            r = self.do("healthy")
            self.assertEqual((r.returncode, r.stdout), (9, "card 2: pages retired for double errors 0 -> 1\n"))
        self.assertEqual(self.do("healthy", "--take").returncode, 0)
        self.assertEqual(self.do("healthy").returncode, 0)
        old, = (self.f / "state").glob("baseline-until-*.json")
        self.assertEqual(json.loads(old.read_text())[2]["errors"], [0, 0, 0])

    def test_an_error_that_only_the_memorys_own_count_tells(self):
        (self.f / "ecc-4").write_text("1")
        r = self.do("healthy")
        self.assertEqual((r.returncode, r.stdout), (9, "card 4: uncorrected memory errors 0 -> 1\n"))

    def test_healthy_writes_the_first_record_when_there_is_none(self):
        (self.f / "state/baseline.json").unlink()
        r = self.do(*self.words("early", 0.1))
        self.assertEqual(r.returncode, 9, r.stdout + r.stderr)
        self.assertIn("run `cards.py healthy` once", r.stdout + r.stderr)
        self.assertEqual(self.do("healthy").returncode, 0)
        self.assertEqual(len(json.loads((self.f / "state/baseline.json").read_text())), 6)
        self.assertIn("all 6 cards are as well as on", self.do("healthy").stdout)
        self.assertEqual(self.do(*self.words("then", 0.1)).returncode, 0)

    def test_a_board_gathers_beside_the_tests_for_one(self):
        stop = time.time() + 240    # about 12 s on a quiet machine; ends as soon as the four cards are there
        ones = []
        board = None
        n = 0
        while time.time() < stop and "four" not in self.story():
            self.end(*(p for p in ones if p.poll() is not None))
            ones = [p for p in ones if p.returncode is None]
            while len(ones) < 7:
                ones.append(self.start(f"o{n}", 1.0, who=f"w{n}"))
                n += 1
            board = board or self.start("four", 0.2, cards="board:A", who="z")
            time.sleep(0.1)
        self.assertIn("four", self.story(), "a request for four never got its cards")
        self.assertEqual(self.story()["four"][2], "0,1,2,3")
        self.end(*ones, board)

    def test_a_later_build_stands_behind_the_first(self):
        busy = [self.start(f"b{i}", "go", cards=str(i), who=f"w{i}") for i in range(6)]
        for i in range(6):
            self.wait_for(f"b{i}")
        guest = self.start("guest", 0.1, build="second", who="early")
        self.in_line("second/early")
        mine = self.start("mine", 0.1, who="late")
        self.in_line("main/late")
        self.go()
        self.end(*busy, guest, mine)
        self.assertEqual(self.order()[6:], ["mine", "guest"])

    def test_quiet_holds_the_others_and_lets_the_timed_run_through(self):
        self.assertEqual(self.do("quiet", "on", "--build", "main", "--why", "the bench").returncode, 0)
        self.assertEqual(self.do(*self.words("no", 0.1, build="second", extra=("--no-wait",))).returncode, 75)
        self.assertEqual(self.do(*self.words("nor", 0.1, extra=("--no-wait",))).returncode, 75)
        self.assertEqual(self.do(*self.words("cell", 0.1, cards="0", extra=("--timed",))).returncode, 0)
        self.do("quiet", "off")
        self.assertEqual(self.do(*self.words("yes", 0.1, build="second")).returncode, 0)

    def test_quiet_for_nobody_keeps_out_timed_runs_too(self):
        """A launch whose driver starts the server itself needs every card empty: a timed test of the same build took one of ours."""
        self.assertEqual(self.do("quiet", "on", "--nobody", "--build", "main").returncode, 2)
        r = self.do("quiet", "on", "--nobody", "--why", "launch 1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = self.do(*self.words("cell", 0.1, cards="0", extra=("--timed", "--no-wait")))
        self.assertEqual(r.returncode, 75, r.stdout)
        self.assertIn("launch 1", r.stdout)
        self.assertIn("launch 1", self.do("status").stdout)
        self.do("quiet", "off")
        self.assertEqual(self.do(*self.words("cell", 0.1, cards="0", extra=("--timed",))).returncode, 0)

    def test_quiet_for_nobody_comes_back_when_every_card_is_free(self):
        """Also behind a timed run, and with somebody in line who would have come next: a test that has its card needs seconds until nvidia-smi sees it."""
        timed = self.start("timed", "enough", cards="0", extra=("--timed",))
        self.wait_for("timed")
        after = self.start("after", 0.1, cards="4", who="c")
        self.in_line("main/c")
        launch = subprocess.Popen([sys.executable, str(CARDS), "quiet", "on", "--nobody", "--why", "launch 1"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=self.env)
        time.sleep(2)
        self.assertIsNone(launch.poll(), "it came back while a timed run was on a card")
        self.go("enough")
        said = launch.communicate(timeout=240)[0]
        self.assertEqual(launch.returncode, 0, said)
        free = self.do("status").stdout
        self.assertEqual(free.count("  free"), 6, free)
        self.do("quiet", "off")
        self.end(timed, after)
        self.assertEqual((timed.returncode, after.returncode), (0, 0))

    def test_a_timed_run_waits_for_the_others_and_keeps_them_out(self):
        before = self.start("before", "go", cards="5", who="b")
        self.wait_for("before")
        timed = self.start("timed", "enough", cards="0", extra=("--timed",))
        self.until("the timed run holds what is free", lambda: self.do("status").stdout.count("held for somebody who gathers") == 5)
        after = self.start("after", 0.1, cards="4", who="c")
        self.in_line("main/c")
        self.go()
        self.wait_for("timed")
        self.go("enough")
        self.end(before, timed, after)
        s = self.story()
        self.assertLessEqual(s["before"][1], s["timed"][0])
        self.assertLessEqual(s["timed"][1], s["after"][0])
        self.assertFalse((self.f / "state/QUIET").exists())

    def test_a_card_of_its_own(self):
        self.do("give", "0", "main/x")
        self.do(*self.words("else", 0.1, who="b"))
        self.do(*self.words("own", 0.1, who="x"))
        self.assertEqual((self.story()["else"][2], self.story()["own"][2]), ("1", "0"))
        self.assertEqual(self.do(*self.words("asked", 0.1, who="b", cards="0")).returncode, 9)

    def test_the_command_for_the_counters_as_its_page_has_it(self):
        """references/kernel-building.md, "What holds it up": the counters need root. The command is run as it stands there, with a sudo that forgets as sudo
        does. The program must land on the card that the door gave (0 is somebody else's), and end by itself before the door's time is over: the
        door cannot end what root began."""
        blocks = [b for b in re.findall(r"```bash\n(.*?)```", (HERE.parent / "references/kernel-building.md").read_text(), re.S) if "ncu" in b]
        self.assertEqual(len(blocks), 1)
        (self.f / "bin/roots").mkdir(parents=True)
        for name in ("env", "timeout"):
            (self.f / "bin/roots" / name).symlink_to(shutil.which(name))
        for name, text in (("bin/sudo", SUDO), ("bin/ncu", '#!/bin/bash\necho "on card $CUDA_VISIBLE_DEVICES by $CUDA_DEVICE_ORDER: $*"\n'), ("bin/cards.py", f'#!/bin/bash\nexec "{sys.executable}" "{CARDS}" "$@"\n'), ("lab", "#!/bin/bash\n")):
            (self.f / name).write_text(text)
            (self.f / name).chmod(0o755)
        self.do("give", "0", "main/other")
        r = subprocess.run(["bash", "-c", blocks[0]], cwd=self.f, env=self.env | {"PATH": f"{self.f / 'bin'}:{os.environ['PATH']}"}, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"(?m)^on card [1-5] by PCI_BUS_ID: .*--clock-control none .*\./lab$")
        self.assertRegex((self.f / "state/ledger.tsv").read_text(), rf"USING\t{re.search(r'on card (.)', r.stdout)[1]}\t")
        soft, hard = map(int, re.search(r"timeout -k (\d+) (\d+)", blocks[0]).groups())
        self.assertLess(soft + hard, int(re.search(r"--seconds (\d+)", blocks[0])[1]))

    def test_the_test_goes_on_when_the_shell_is_cut_off(self):
        p = self.start("alone", "go", cards="2")
        self.wait_for("alone")
        p.send_signal(signal.SIGKILL)
        p.wait()
        p.stdout.close()
        self.assertEqual(self.do(*self.words("behind", 0.1, cards="2", who="b", extra=("--no-wait",))).returncode, 75)
        then = self.start("then", 0.1, cards="2", who="b")
        self.in_line("main/b")
        self.go()
        self.end(then)
        self.assertEqual(then.returncode, 0)
        s = self.story()
        self.assertIsNotNone(s["alone"][1])
        self.assertLessEqual(s["alone"][1], s["then"][0])

    def test_an_agents_tool_that_ends_all_below_it_does_not_reach_the_program(self):
        """So Claude Code ends a command whose time is over: SIGTERM to it and to everything that descends from it. A program on a card must not be
        ended so, but frozen first, and only by the door."""
        p = self.start("long", "go", cards="2")
        self.wait_for("long")
        tree = [p.pid]
        for pid in tree:
            tree += [int(x) for task in Path(f"/proc/{pid}/task").glob("*/children") for x in task.read_text().split()]
        self.assertNotIn(int((self.f / "pids-2").read_text()), tree)
        for pid in tree:
            os.kill(pid, signal.SIGTERM)
        said = p.communicate(timeout=400)[0]
        self.assertEqual((p.returncode, "told to stop" in said), (137, True), said)
        self.assertEqual(self.do(*self.words("next", 0.1, cards="2", extra=("--no-wait",))).returncode, 0)

    def test_a_closed_terminal_ends_no_test_and_a_word_does(self):
        for number, exit_code in ((signal.SIGHUP, 0), (signal.SIGTERM, 137), (signal.SIGINT, 137)):     # 137: ended by force
            with self.subTest(number.name):
                (self.f / "go").unlink(missing_ok=True)
                p = self.start(number.name, "go", cards="2")
                self.wait_for(number.name)
                p.send_signal(number)
                if exit_code == 0:
                    time.sleep(1)
                    self.assertIsNone(self.story()[number.name][1])
                    self.go()
                said = p.communicate(timeout=400)[0]
                self.assertEqual((p.returncode, "told to stop" in said), (exit_code, exit_code != 0), said)

    def test_a_word_to_a_watcher_that_is_gone(self):
        """The watcher was ended by force, and SIGTERM comes before the command that waits has seen it: it says how the run ended all the same."""
        p = self.start("long", "go", cards="2")
        self.wait_for("long")
        watcher = int(Path(f"/proc/{(self.f / 'pids-2').read_text().strip()}/stat").read_text().rsplit(")", 1)[1].split()[1])
        p.send_signal(signal.SIGSTOP)
        os.kill(watcher, signal.SIGKILL)
        self.until("the watcher is gone", lambda: not Path(f"/proc/{watcher}").exists())
        p.send_signal(signal.SIGTERM)
        p.send_signal(signal.SIGCONT)
        said = p.communicate(timeout=400)[0]
        self.go()
        self.assertEqual((p.returncode, "EXIT 70" in said, "Traceback" in said), (70, True, False), said)

    def test_a_kernel_log_that_cannot_be_read_is_an_error(self):
        for log in (["true"], ["echo", "-- No entries --"]):   # the second is journalctl's word for the same, without -q
            with self.subTest(log):
                self.change(kernel_log=log)
                r = self.do(*self.words("blind", 0.1))
                self.assertEqual(r.returncode, 9)
                self.assertIn("card faults would go unseen", r.stdout)

    def test_processor_work_waits_for_quiet_too(self):
        self.do("quiet", "on")
        self.assertEqual(self.do(*self.words("cpu", 0.1, cards="none", extra=("--no-wait",))).returncode, 75)
        self.do("quiet", "off")
        r = self.do(*self.words("cpu", 0.1, cards="none"))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_watch_tells_of_idle_cards(self):
        sys.path.insert(0, str(CARDS.parent))
        import contextlib
        import io
        import campaign
        import cards
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cards.watch(campaign.load(self.f / "campaign.json"), 0.001, 0.5, looks=4, every=0.05)
        self.assertIn("6 of 6 cards idle", out.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=1)
