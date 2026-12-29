#!/usr/bin/env python3
"""Every template that a program reads, filled in and run the way somebody does it who builds a server with them. No card.

  test_templates.py Window    window.conf, chain.sh, arms/ and the commands of OPERATIONS.md, against a stand-in engine. Needs curl, as the
                              template's health command does
  test_templates.py Files     campaign.json, switches.json, a DELIVERY.json, the pages with figures, the commands of PRIVACY.md. Needs git

A stand-in is only what a person writes for the own build: run/serve.sh, run/stop.sh, tools/capture.py, tools/rehearsal.py; and nvidia-smi
and the kernel's log. The templates are taken as they lie there; paths, ports, the time limit and the marks are filled in, nothing else."""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
T, S = SKILL / "templates", SKILL / "scripts"
sys.path[:0] = [str(S), str(SKILL / "tests")]
import stub_gh  # noqa: E402
from campaign import own_git  # noqa: E402

# Nobody runs these; the repository's tests/test_repository.py looks up every command they name
READ_BY_PEOPLE = {"AGENTS.md", "BUILD-STATE.md", "CLAUDE.md", "CREDITS.md", "HANDOVER.md", "IDEAS.md", "KERNEL-BRIEF.md", "KERNEL-ENTRY.md", "LANE-BRIEF.md", "LAUNCHES.md", "ORDERS.md",
                  "PLAN.md", "REVIEWER-BRIEF.md", "RULE.md", "state.json"}
RUN_HERE = {"window.conf", "chain.sh", "arms", "OPERATIONS.md", "campaign.json", "upstream.json", "switches.json", "DELIVERY.json", "PRIVACY.md", "README.template.md",
            "MODEL-CARD.template.md", "POST.template.md", "PROGRESS.md"}

ENGINE = r'''"""engine.py --port PORT ... : answers /health and /answers. A file ill.PORT or silent.PORT beside it is its mood on that port."""
import http.server, json, os, signal, sys, threading, time
from pathlib import Path
here, port = Path(__file__).resolve().parent, sys.argv[sys.argv.index("--port") + 1]
mine, mood = here / f"pid.{port}", lambda name: (here / f"{name}.{port}").exists()
def end(*a):
    mine.unlink(missing_ok=True)
    os._exit(0)
signal.signal(signal.SIGTERM, end)
threading.Timer(300, end).start()   # should everybody forget it
for i in range(12):
    print(f"worker {i} ready\nmemory limit set on card {i}", flush=True)
class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if mood("silent"):
            time.sleep(60)
        switch = {name: os.environ.get(f"NEW_SWITCH_{name}") == "1" for name in "AB"}   # as the arm's .env says: A changes an answer, B breaks it off
        ids = [[1, 2, 3], [4, 5, 6 + switch["A"]]]
        body = json.dumps({"prompts": [{"id": str(i), "prompt_sha256": f"p{i}", "token_ids": x, "finish_reason": "stop"} for i, x in enumerate(ids)]})
        self.send_response(503 if mood("ill") or (switch["B"] and self.path == "/answers") else 200)
        self.end_headers()
        self.wfile.write(body.encode())
    def log_message(self, *a):
        pass
server = http.server.ThreadingHTTPServer(("127.0.0.1", int(port)), Handler)
mine.write_text(str(os.getpid()))
server.serve_forever()
'''
OF_THEIR_OWN = {
    "run/engine.py": ENGINE,
    "run/serve.sh": '#!/bin/bash\n# --port PORT [--profile serving]\ncd "$(dirname "$0")"\n[ ! -e "card_error_at_start.$2" ] || echo "NVRM: Xid (PCI): 31" >>kernel.log\nexec python3 engine.py "$@"\n',
    "run/stop.sh": '#!/bin/bash\n# --port PORT\ncd "$(dirname "$0")"\n[ ! -e "stuck.$2" ] || exit 1\n[ -e "pid.$2" ] || exit 0\nkill "$(cat "pid.$2")"; while [ -e "pid.$2" ]; do sleep 0.05; done\n'
                   '[ ! -e "card_error_at_stop.$2" ] || echo "NVRM: Xid (PCI): 31" >>kernel.log\n',
    "run/kernel.log": "kernel: started\n",
    "run/profile.yaml": "port: 8001\nslots: 4\n",
    "run/serving-config.json": '{"files": ["profile.yaml"], "settings": {"SLOTS": "4"}, "ignore_lines": ["port:"]}\n',
    "accepted/capture.json": '{"prompts": [{"id": "0", "prompt_sha256": "p0", "token_ids": [1, 2, 3], "finish_reason": "stop"}, {"id": "1", "prompt_sha256": "p1", "token_ids": [4, 5, 6], "finish_reason": "stop"}]}\n',
    "tools/capture.py": 'import sys, urllib.request\nport, out = sys.argv[sys.argv.index("--port") + 1], sys.argv[sys.argv.index("--out") + 1]\n'
                        'with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{port}/answers", timeout=60) as r:\n    said = r.read()\nopen(out, "wb").write(said)\n',
    "tools/rehearsal.py": 'import sys\nwith open(sys.argv[sys.argv.index("--samples") + 1], "w") as f:\n    f.writelines(f"{1000 + t},{card},{30000 + t}\\n" for t in range(6) for card in range(12))\n',
    "bin/journalctl": '#!/bin/bash\ncat "$(dirname "$0")/../run/kernel.log"\n',
    "bin/nvidia-smi": '#!/bin/bash\nused=4; compgen -G "$(dirname "$0")/../run/pid.*" >/dev/null && used=30000\nfor i in {0..11}; do echo $used; done\n',
}


ROOM = "/tmp" if " " in tempfile.gettempdir() else None   # the paths in the templates stand without quotes
Ran = tuple[int, str, str]   # exit code, last line, everything it said
Up = tuple[bool, bool]       # does something listen on the test port, on the public port?


class Build:
    """A build's folder as references/phases/04-harness.md lays it out. `ports`: for arms, for users."""

    def __init__(self, home: Path, ports: tuple[int, int], boot_s: int = 60) -> None:
        self.home, self.ports = home, ports
        for name in ("window/arms", "run/state", "tools", "accepted", "receipts", "bin"):
            (home / name).mkdir(parents=True)
        for name, text in OF_THEIR_OWN.items():
            (home / name).write_text(text)
        for name in ("journalctl", "nvidia-smi"):
            (home / "bin" / name).chmod(0o755)
        for name, to in (("window_driver.sh", "window"), ("serving_record.py", "window"), ("identity_judge.py", "tools"), ("mem_sampler.py", "tools")):
            shutil.copy(S / name, home / to)
        self.fill("chain.sh", "window/chain.sh", ("/path/to/build", str(home)))
        self.fill("window.conf", "window.conf", ("/path/to/build", str(home)), ("TEST_PORT=8001", f"TEST_PORT={ports[0]}"), ("SERVE_PORT=8000", f"SERVE_PORT={ports[1]}"),
                  ("BOOT_TIMEOUT_S=600", f"BOOT_TIMEOUT_S={boot_s}"))
        self.arm("off")
        if self.run("python3 window/serving_record.py write run/serving-config.json run/state/SERVE-CHECKED.json")[0]:
            raise AssertionError("no record of a full check could be written")

    def fill(self, template: str, to: str, *marks: tuple[str, str]) -> None:
        text = (T / template).read_text()
        for old, new in marks:
            if old not in text:
                raise AssertionError(f"templates/{template} has no {old} to fill in")
            text = text.replace(old, new)
        (self.home / to).write_text(text)

    def arm(self, name: str, switch: str = "") -> None:
        self.fill("arms/off.env", f"window/arms/{name}.env", *([(f"NEW_SWITCH_{switch}=0", f"NEW_SWITCH_{switch}=1")] if switch else []))
        self.fill("arms/off.bootchecks", f"window/arms/{name}.bootchecks")
        self.fill("arms/off.lines", f"window/arms/{name}.lines", ("receipts/off", f"receipts/{name}"))

    def mood(self, name: str, port: int) -> None:
        (self.home / f"run/{name}.{port}").touch()

    def run(self, command: str, arms: str = "off", cwd: Path | None = None) -> Ran:
        others = {"http_proxy": "http://127.0.0.1:9", "all_proxy": "http://127.0.0.1:9", "CDPATH": "."}   # settings of somebody's own, which must not matter
        env = {k: v for k, v in os.environ.items() if k.lower() not in ("port", "no_proxy")} | others | {"ARMS": arms, "PATH": f"{self.home / 'bin'}:{os.environ['PATH']}"}
        r = subprocess.run(["bash", "-c", command], cwd=cwd or self.home, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=240)
        return r.returncode, (r.stdout.splitlines() or [""])[-1], r.stdout

    def window(self, arms: str = "off") -> Ran:
        return self.run(f"bash {self.home}/window/chain.sh w1", arms, Path("/"))   # from wherever somebody stands

    def up(self) -> Up:
        def one(port: int) -> bool:
            with socket.socket() as s:
                return s.connect_ex(("127.0.0.1", port)) == 0
        return one(self.ports[0]), one(self.ports[1])

    def operations(self, what: str, tag: str) -> str:
        """The command that OPERATIONS.md gives for it."""
        found = [c for c, words in re.findall(r"(?m)^    (bash window/.+?) +# (.+)$", (T / "OPERATIONS.md").read_text()) if words.startswith(what)]
        if len(found) != 1:
            raise AssertionError(f"OPERATIONS.md gives {len(found)} commands for {what!r}")
        return found[0].replace("TAG", tag)

    def clean(self) -> None:
        for p in (self.home / "run").glob("pid.*"):
            with contextlib.suppress(ProcessLookupError):
                os.kill(int(p.read_text()), signal.SIGKILL)


SERVES, SILENCE = (False, True), (False, False)
BOOT_S = {"ill": 10, "silent": 3}   # where health never comes; the others have a minute, for a busy machine


class Window(unittest.TestCase):
    """The cases are played at the same time, each with a build of its own: every boot costs the driver two seconds of waiting."""
    got: dict[str, Future]

    @classmethod
    def setUpClass(cls) -> None:
        home = Path(tempfile.mkdtemp(dir=ROOM))
        cls.addClassCleanup(shutil.rmtree, home, ignore_errors=True)
        plays: dict[str, Callable[[Build], tuple]] = {name.removeprefix("play_"): getattr(cls, name) for name in dir(cls) if name.startswith("play_")}
        ports = []
        for _ in range(2 * len(plays)):   # bound and never listening until the end: the engine may take it, no other program is given it
            s = socket.socket()
            cls.addClassCleanup(s.close)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("127.0.0.1", 0))
            ports.append(s.getsockname()[1])
        cls.got = {}
        with ThreadPoolExecutor(len(plays)) as pool:
            for i, (name, play) in enumerate(plays.items()):
                b = Build(home / name, (ports[2 * i], ports[2 * i + 1]), BOOT_S.get(name, 60))
                cls.addClassCleanup(b.clean)
                cls.got[name] = pool.submit(play, b)

    @staticmethod
    def play_day(b: Build) -> tuple[tuple[Ran, Up], ...]:
        for name, switch in (("changed", "A"), ("broken", "B"), ("same", "")):
            b.arm(name, switch)
        return tuple((b.run(b.operations(what, tag), "off changed broken same"), b.up()) for tag, what in (("d1", "start from nothing"), ("d2", "a window"), ("d3", "stop what serves")))

    def test_a_day_by_the_commands_of_the_operations_page(self) -> None:
        start, window, stop = self.got["day"].result()
        self.assertEqual((start[0][0], start[1]), (0, SERVES), start[0][2])
        self.assertEqual((window[0][0], window[1]), (0, SERVES), window[0][2])
        # An answer that differs is a FAIL; a tool that broke off before the judge has judged nothing.
        self.assertRegex(window[0][1], r"^CHAIN d2 DONE arms: off=0 changed=33 broken=34 same=0 \(.*THE BUILD SERVES")
        self.assertEqual((stop[0][0], stop[1]), (0, SILENCE), stop[0][2])

    @staticmethod
    def play_stale(b: Build) -> tuple[Ran, Up]:
        (b.home / "run/profile.yaml").write_text("port: 8001\nslots: 5\n")
        return b.window(), b.up()

    def test_a_profile_that_was_never_checked_does_not_serve(self) -> None:
        (code, last, said), up = self.got["stale"].result()
        self.assertEqual((code, up), (36, SILENCE), said)
        self.assertRegex(last, r"off=0; the serving record is STALE.*NOTHING SERVES")

    @staticmethod
    def play_error_at_stop(b: Build) -> tuple[Ran, Up]:
        b.mood("card_error_at_stop", b.ports[0])
        return b.window(), b.up()

    def test_a_card_error_while_an_arm_stops_ends_the_window(self) -> None:
        (code, last, said), up = self.got["error_at_stop"].result()
        self.assertEqual((code, up), (14, SILENCE), said)
        self.assertRegex(last, "Xid count changed while off was stopped: nothing more stopped or started")

    @staticmethod
    def play_error_at_start(b: Build) -> Ran:
        b.mood("card_error_at_start", b.ports[1])
        return b.window()

    def test_a_card_error_in_the_serving_boot_is_no_success(self) -> None:
        code, last, said = self.got["error_at_start"].result()
        self.assertEqual(code, 14, said)
        self.assertRegex(last, "Xid count changed during the serving boot")

    @staticmethod
    def play_ill(b: Build) -> tuple[Ran, Up, Ran, Up]:
        b.mood("ill", b.ports[1])
        window, up = b.window(), b.up()
        named = re.search(r"may still run: (bash .+? stop);", window[1])
        return window, up, b.run(named[1] if named else "false"), b.up()

    def test_a_serving_boot_without_health_may_still_run(self) -> None:
        (code, last, said), up, stop, after = self.got["ill"].result()
        self.assertEqual((code, up), (30, SERVES), said)
        self.assertNotIn("NOTHING SERVES", last)
        self.assertEqual((stop[0], after), (0, SILENCE), f"the last line names a command that ends it: {last}\n{stop[2]}")

    @staticmethod
    def play_silent(b: Build) -> Ran:
        b.mood("silent", b.ports[0])
        return b.run("bash window/window_driver.sh window.conf w1 boot off")

    def test_a_server_that_says_nothing_is_not_waited_for_without_end(self) -> None:
        code, last, said = self.got["silent"].result()
        self.assertEqual(code, 30, said)
        self.assertIn("no health after 3s", last)

    @staticmethod
    def play_stuck(b: Build) -> tuple[Ran, Up]:
        b.run(b.operations("start from nothing", "w0"))
        b.mood("stuck", b.ports[1])
        return b.window(), b.up()

    def test_what_does_not_stop_is_not_said_to_be_gone(self) -> None:
        (code, last, said), up = self.got["stuck"].result()
        self.assertEqual((code, up), (20, SERVES), said)
        self.assertNotIn("NOTHING SERVES", last)

    @staticmethod
    def play_missing(b: Build) -> tuple[Ran, Up]:
        b.run(b.operations("start from nothing", "w0"))
        return b.window("off variant"), b.up()

    def test_a_missing_arm_is_found_before_anything_stops(self) -> None:
        (code, last, said), up = self.got["missing"].result()
        self.assertEqual((code, up), (9, SERVES), said)
        self.assertIn("nothing done", last)


class Files(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        own_git()
        os.environ.pop("VOLTA_CAMPAIGN", None)

    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory(dir=ROOM)
        self.addCleanup(t.cleanup)
        self.home = Path(t.name).resolve()
        self.env = os.environ | stub_gh.put(self.home / "bin")

    def do(self, *words: str, want: int = 0, cwd: Path | None = None) -> str:
        """A command as a page writes it: the skill's tools by their names."""
        r = subprocess.run([w for x in words for w in ([sys.executable, str(S / x)] if x.endswith(".py") and (S / x).is_file() else [x])], cwd=cwd or self.home, env=self.env, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, want, f"{' '.join(words)}\n{r.stdout}{r.stderr}")
        return r.stdout

    def test_a_switch_from_the_builder_to_the_launch_file(self) -> None:
        for name in ("campaign.json", "upstream.json"):
            shutil.copy(T / name, self.home)
        found = re.findall(r"(?m)^  (\S+)  (?:model|shared), ", self.do("upstream.py", "sweep"))
        self.do("upstream.py", "judge", ",".join(found), "no", "this test builds something else")
        listed = json.loads((T / "switches.json").read_text())
        (self.home / "switches.json").write_text(json.dumps(listed | {"switches": []}))   # its two are an example: replace them
        engine = self.home / "engine"
        engine.mkdir()
        self.do("git", "init", "-q", cwd=engine)
        self.do("git", "commit", "-q", "--allow-empty", "-m", "the engine", cwd=engine)
        self.do("campaign.py", "builder", "gate")
        place, tree = self.home / "builders/gate", self.home / "worktrees/gate"
        self.assertIn("REFUSED", self.do("take_delivery.py", "check", str(place / "DELIVERY.json"), want=1))   # nobody filled it in
        shutil.copy(T / "KERNEL-BRIEF.md", place / "BRIEF.md")   # a round of the work, from the pages as they are made here
        said = 'from pathlib import Path; page = Path("PROGRESS.md"); page.write_text(page.read_text().replace("## Tried", "tried one form\\n\\n## Tried"))'
        self.assertIn("NOT FINISHED after 1 round,", self.do("rounds.py", str(place), "--hours", "0.02", "--rounds", "1", "--", sys.executable, "-c", said, want=75))
        self.assertRegex((place / "PROGRESS.md").read_text(), r"(?s)^# gate: .*## Now.*tried one form.*## Tried.*## Log.* begun: ")
        (tree / "gate.py").write_text("one program\n")
        self.do("git", "add", "gate.py", cwd=tree)
        self.do("git", "commit", "-q", "-m", "one program", cwd=tree)
        (place / "build").mkdir()
        (place / "build/fast_gate.so").write_bytes(b"program")
        text = (place / "DELIVERY.json").read_text()
        text = text.replace("0" * 64, hashlib.sha256(b"program").hexdigest()).replace('"0000000"', json.dumps(self.do("git", "rev-parse", "HEAD", cwd=tree).strip()))
        (place / "DELIVERY.json").write_text(text)
        self.assertIn("FITS: 1 switches with it", self.do("take_delivery.py", "check", str(place / "DELIVERY.json")))
        self.assertIn("TAKEN", self.do("take_delivery.py", "take", str(place / "DELIVERY.json")))
        self.assertEqual((engine / "gate.py").read_text(), "one program\n")
        self.do("switches.py", "check", "switches.json")
        self.do("switches.py", "arms", "switches.json", "arms")
        self.assertIn("\nFAST_GATE=1\n", "\n" + (self.home / "arms/all-on.env").read_text())

    def test_the_example_list_and_the_commands_of_the_launches_page(self) -> None:
        shutil.copy(T / "switches.json", self.home)
        self.do("switches.py", "arms", "switches.json", "arms")
        page = (T / "LAUNCHES.md").read_text()
        for name in set(re.findall(r"`(arms/[\w-]+\.env)`", page)) | {"arms/base.env"}:
            self.assertTrue((self.home / name).is_file(), f"LAUNCHES.md names {name}")
        self.assertIn("NEXT LAUNCH 1: halving-1.env", self.do(*re.search(r"`(switches\.py halve [^`]+)`", page)[1].split()))
        self.assertTrue((self.home / "halving-1.env").is_file())

    def test_the_pages_with_figures(self) -> None:
        """From a bench's figures (test_bench.py shows that it measures these names) and a file with what no bench knows."""
        pages = sorted(T.glob("*.template.md"))
        marks = {m for p in pages for m in re.findall(r"\{\{([^{}:]+)", p.read_text())}
        facts = {"date": "2030-01-02", "commit": "1a2b3c4", "first_start_min": 25, "second_start_min": 11, "experts_gib": 180.2, "rest_gib": 40, "score_a_original": 81.2, "score_a_here": 81.0, "score_a_spread": 0.6}
        measured = {m: 1234.5 for m in marks if re.match("(read|turn|write|together)_", m)}
        self.assertEqual(marks - set(measured), set(facts), "a mark that nobody can fill, or a fact that no page asks for")
        (self.home / "results.json").write_text(json.dumps(measured))
        (self.home / "facts.json").write_text(json.dumps(facts))
        for p in pages:
            out = self.home / "out" / p.name.replace(".template", "")
            self.assertIn("NOT WRITTEN", self.do("fill_page.py", "fill", str(p), "results.json", "--out", str(out), want=1))
            self.assertFalse(out.exists())
            self.do("fill_page.py", "fill", str(p), "results.json", "facts.json", "--out", str(out))
            self.assertIn("1,234", out.read_text())
        self.assertIn(f"no open mark in {len(pages)} files", self.do("fill_page.py", "check", "out"))

    def test_the_commands_of_the_privacy_page(self) -> None:
        tree, outside = self.home / "tree", self.home / "outside"
        for folder in (tree, outside):
            folder.mkdir()
        (outside / "deny.txt").write_text("cellar-host\n")
        (tree / "README.md").write_text("A build.\n")
        self.do("git", "init", "-q", cwd=tree)
        self.do("git", "add", "README.md", cwd=tree)
        self.do("git", "commit", "-q", "-m", "The build", cwd=tree)
        lines = re.search(r"```bash\n(.*?)```", (T / "PRIVACY.md").read_text(), re.S)[1].splitlines()
        self.assertEqual(len(lines), 4)

        def codes(commits: str) -> list[int]:
            marks = (("<tree>", str(tree)), ("<path>", str(outside)), ("<range>", commits), ("python3 boundary_check.py", shlex.join([sys.executable, str(S / "boundary_check.py")])))
            out = []
            for line in lines:
                for old, new in marks:
                    line = line.replace(old, new)
                out.append(subprocess.run(["bash", "-c", line], cwd=tree, capture_output=True, text=True, timeout=60).returncode)
            return out

        self.assertEqual(codes("HEAD"), [0, 0, 0, 0])
        self.do("git", "commit", "-q", "--allow-empty", "-m", "Measured on cellar-host", cwd=tree)
        self.assertEqual(codes("HEAD"), [0, 0, 1, 0], "the second time as well: a commit message names a host")
        self.assertEqual(codes("HEAD..HEAD"), [0, 0, 3, 0], "no commit is no pass")

    def test_the_commands_that_bring_a_pull_request_here(self) -> None:
        """The two git lines of upstream-sources.md, on a repository made here: they show the request's own commits, and what is new once its head has moved."""
        take, moved = re.findall(r"^git fetch https://github\.com/1CatAI/1CatRT .*$", (SKILL / "references/upstream-sources.md").read_text(), re.M)
        theirs, mine = self.home / "theirs", self.home / "mine"
        for d in (theirs, mine):
            d.mkdir()
            self.do("git", "init", "-q", "-b", "main", cwd=d)

        def commit(branch: str, text: str, message: str) -> str:
            self.do("git", "checkout", "-q", *branch.split(), cwd=theirs)
            (theirs / "kernel.cu").write_text(text)
            self.do("git", "add", "kernel.cu", cwd=theirs)
            self.do("git", "commit", "-q", "-m", message, cwd=theirs)
            if "request" in branch:
                self.do("git", "update-ref", "refs/pull/7/head", "HEAD", cwd=theirs)
            return self.do("git", "rev-parse", "HEAD", cwd=theirs).strip()

        def run(line: str) -> str:
            for mark, word in (("https://github.com/1CatAI/1CatRT", str(theirs)), ("<N>", "7"), ("<commit taken, all 40 characters>", taken), ("<commit taken>", taken)):
                line = line.replace(mark, word)
            return self.do("bash", "-c", line, cwd=mine)

        commit("-B main", "rows\n", "the engine")
        tiles = "".join(f"tile {i}\n" for i in range(12))
        taken = commit("-B request main", "rows\n" + tiles, "tiles of 8 rows")
        self.assertRegex(run(take), r"\A[0-9a-f]+ tiles of 8 rows\n\Z")
        commit("main", "rows\nwarps\n", "warps")          # its author puts it onto a newer main, and adds a line
        commit("-B request main", "rows\nwarps\n" + tiles + "and their ends\n", "tiles of 8 rows")
        self.assertRegex(run(take), r"\A[0-9a-f]+ tiles of 8 rows\n\Z")
        self.assertIn("+and their ends", run(moved))

    def test_none_is_left_out(self) -> None:
        self.assertEqual({p.name for p in T.iterdir()}, RUN_HERE | READ_BY_PEOPLE, "a new template is filled in and run here, or stands among those that only people read")


if __name__ == "__main__":
    unittest.main()
