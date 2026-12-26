#!/usr/bin/env python3
"""CPU test of scripts/cards.py with a pretended machine: six cards on two boards, an nvidia-smi and a kernel log made of files.
Every expectation is what the head of cards.py promises, checked from outside: exit codes, the ledger, who ran beside whom."""
import json
import os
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
           "retired_pages.double_bit.count": read("retired", i, "0"), "retired_pages.pending": "No", "pcie.link.width.current": read("width", i, "16")}
    print(", ".join(str(say.get(name, 0)) for name in q[1].split(",")))
'''
# A pretended test: says it is on its cards, notes when it began and ended, may leave a child behind or write an Xid line.
PROGRAM = r'''#!/usr/bin/env python3
import os, subprocess, sys, time
from pathlib import Path
F, name, seconds = Path(sys.argv[1]), sys.argv[2], float(sys.argv[3])
how = sys.argv[4] if len(sys.argv) > 4 else ""
cards = [c for c in os.environ["CARDS"].split(",") if c]
for c in cards:
    with (F / f"pids-{c}").open("a") as f: f.write(f"{os.getpid()} ")
note = lambda what: open(F / "story", "a").write(f"{time.time():.3f} {what} {name} {','.join(cards)}\n")
note("begins")
print("visible", os.environ["CUDA_VISIBLE_DEVICES"], os.environ["CUDA_DEVICE_ORDER"], flush=True)
if how == "leaves":
    child = subprocess.Popen(["sleep", "60"], start_new_session=True)
    for c in cards:
        with (F / f"pids-{c}").open("a") as f: f.write(f"{child.pid} ")
if how == "hot": (F / f"heat-{cards[0]}").write_text("83")
if how.startswith("xid"):
    with (F / "kernel.log").open("a") as f: f.write(f"2030-01-01T00:00:{time.time() % 60:09.6f} host kernel: NVRM: Xid (PCI:0000:{16 + int(cards[0]):02x}:00): {how[3:]}, pid={os.getpid()}, name=python\n")
time.sleep(seconds)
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
        self.change(builds=["main", "second"], longest_s={"main": 60, "second": 60}, fast=[4, 5], drain_s=0.2)

    def tearDown(self):
        self.tmp.cleanup()

    def change(self, **fields):
        d = json.loads((self.f / "campaign.json").read_text())
        d["cards"].update(fields)
        (self.f / "campaign.json").write_text(json.dumps(d))

    def do(self, *args, **more):
        return subprocess.run([sys.executable, str(CARDS), *args], capture_output=True, text=True, env=self.env, timeout=90, **more)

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

    def wait_for(self, name, seconds=15):
        for _ in range(int(seconds * 20)):
            if name in self.story():
                return
            time.sleep(0.05)
        self.fail(f"{name} did not begin; {self.do('status').stdout}")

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

    def test_two_never_meet_on_one_card(self):
        many = [self.start(f"t{i}", 0.6, cards="4", who=f"w{i}") for i in range(3)]
        for p in many:
            p.communicate(timeout=60)
            self.assertEqual(p.returncode, 0)
        spans = sorted(v[:2] for v in self.story().values())
        for (_, end), (begin, _) in zip(spans, spans[1:]):
            self.assertLessEqual(end, begin)

    def test_a_builder_has_three_seats(self):
        many = [self.start(f"s{i}", 2.5) for i in range(4)]
        for p in many:
            p.communicate(timeout=60)
        s = sorted(self.story().values())
        self.assertGreaterEqual(s[3][0], min(x[1] for x in s[:3]))   # the fourth waited for one of the first three though six cards were free

    def test_a_full_card_is_left_alone(self):
        (self.f / "used-0").write_text("5000")
        self.do(*self.words("there", 0.1))
        self.assertEqual(self.story()["there"][2], "1")

    def test_time_over_ends_it_with_everything_it_started(self):
        r = self.do(*self.words("long", 60, "leaves", cards="1", extra=("--seconds", "2")))
        self.assertEqual(r.returncode, 124, r.stdout)
        for pid in (self.f / "pids-1").read_text().split():
            self.assertFalse(Path(f"/proc/{pid}").exists() and "Z" not in Path(f"/proc/{pid}/stat").read_text().split(")")[1][:3], "a process is left")

    def test_what_a_run_leaves_on_the_card_is_ended(self):
        r = self.do(*self.words("left", 2.5, "leaves", cards="1"))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("left 1 process(es) on the cards, ended now", r.stdout)

    def test_heat_stops_it(self):
        r = self.do(*self.words("hot", 30, "hot", cards="3"))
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

    def test_a_card_that_is_ill_leaves_the_line_even_with_the_owners_word(self):
        self.change(owner_word_on_program_faults="2030-01-01: go on")
        self.do(*self.words("bad", 0.2, "xid48", cards="0"))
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
        stop = time.time() + 60     # about 12 s on a quiet machine; ends as soon as the four cards are there
        ones = []
        board = None
        n = 0
        while time.time() < stop and "four" not in self.story():
            ones = [p for p in ones if p.poll() is None]
            while len(ones) < 7:
                ones.append(self.start(f"o{n}", 1.0, who=f"w{n}"))
                n += 1
            board = board or self.start("four", 0.2, cards="board:A", who="z")
            time.sleep(0.1)
        self.assertIn("four", self.story(), "a request for four never got its cards")
        self.assertEqual(self.story()["four"][2], "0,1,2,3")
        for p in [*ones, board]:
            p.communicate(timeout=60)

    def test_a_later_build_stands_behind_the_first(self):
        busy = [self.start(f"b{i}", 3, cards=str(i), who=f"w{i}") for i in range(6)]
        for i in range(6):
            self.wait_for(f"b{i}")
        guest = self.start("guest", 0.2, build="second")
        time.sleep(1)
        mine = self.start("mine", 2.5, who="late")
        for p in [*busy, guest, mine]:
            p.communicate(timeout=60)
        self.assertLess(self.story()["mine"][0], self.story()["guest"][0])

    def test_quiet_holds_the_others_and_lets_the_timed_run_through(self):
        self.assertEqual(self.do("quiet", "on", "--build", "main", "--why", "the bench").returncode, 0)
        self.assertEqual(self.do(*self.words("no", 0.1, build="second", extra=("--no-wait",))).returncode, 75)
        self.assertEqual(self.do(*self.words("nor", 0.1, extra=("--no-wait",))).returncode, 75)
        self.assertEqual(self.do(*self.words("cell", 0.1, cards="0", extra=("--timed",))).returncode, 0)
        self.do("quiet", "off")
        self.assertEqual(self.do(*self.words("yes", 0.1, build="second")).returncode, 0)

    def test_a_timed_run_waits_for_the_others_and_keeps_them_out(self):
        before = self.start("before", 2, cards="5", who="b")
        self.wait_for("before")
        timed = self.start("timed", 2, cards="0", extra=("--timed",))
        time.sleep(1)
        after = self.start("after", 0.1, cards="4", who="c")
        for p in (before, timed, after):
            p.communicate(timeout=60)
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

    def test_the_test_goes_on_when_the_shell_is_cut_off(self):
        p = self.start("alone", 3, cards="2")
        self.wait_for("alone")
        p.send_signal(signal.SIGKILL)
        p.wait()
        p.stdout.close()
        self.assertEqual(self.do(*self.words("behind", 0.1, cards="2", who="b", extra=("--no-wait",))).returncode, 75)
        self.assertEqual(self.do(*self.words("then", 0.1, cards="2", who="b")).returncode, 0)
        s = self.story()
        self.assertIsNotNone(s["alone"][1])
        self.assertLessEqual(s["alone"][1], s["then"][0])

    def test_a_kernel_log_that_cannot_be_read_is_an_error(self):
        self.change(kernel_log=["true"])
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
