#!/usr/bin/env python3
"""walkthrough.py [FOLDER] : a whole campaign in a minute, on any computer, without a card.

It plays the stages of skills/pli-volta-builder/references/staged-campaign.md with the real tools: what others have, five agents that build, one door
to eight cards, a kernel broken on purpose, five switches flipped on together, one of them that changes the answers, the search for it, a bench,
a page, the cards handed on. Every command is shown with what it printed.

Pretended are the machine (an nvidia-smi and a kernel log made of files), the agents, the engine and its server, and every time that somebody
"measured". None of its figures says anything about a real card. The tools and the order of the steps are the real ones. What GitHub says
is recorded: real answers of 28 December 2026 about another model; nothing is asked of the net.

FOLDER   where the campaign is laid out; it stays there to be looked at. Without it a temporary folder is used and removed.
Needs Python 3.10 or later, git and tmux (a server of its own). Exit 0: every step ended as it should (check.sh runs this as a test).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/pli-volta-builder"
S = SKILL / "scripts"
sys.path.insert(0, str(SKILL / "tests"))
import stub_gh  # noqa: E402

SMI = r'''#!/usr/bin/env python3
import sys
N = 8
if sys.argv[1:2] == ["topo"]:
    print("\t" + "\t".join(f"GPU{i}" for i in range(N)) + "\tCPU Affinity")
    for i in range(N): print(f"GPU{i}\t" + "\t".join(" X " if i == j else "NV2" if i // 4 == j // 4 else "SYS" for j in range(N)) + "\t0-23")
    sys.exit()
q = next(a for a in sys.argv if a.startswith("--query")).split("=")
if q[0] == "--query-compute-apps": sys.exit()
only = sys.argv[sys.argv.index("-i") + 1].split(",") if "-i" in sys.argv else range(N)
for i in map(int, only):
    say = {"index": i, "pci.bus_id": f"00000000:{16 + i:02X}:00.0", "temperature.gpu": 40 + i, "retired_pages.pending": "No", "pcie.link.width.current": 16}
    print(", ".join(str(say.get(name, 0)) for name in q[1].split(",")))
'''
ENGINE = r'''"""A pretended engine. Each builder adds one file under switches/ that says what the switch does to a step; a switch works when its variable is 1.
serve.py URL-FILE serves; serve.py --check says whether it would start with these settings."""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, os.environ["STAND_IN"])
from stub_server import Stub
here, step_s, read_per_s, shift = Path(__file__).parent, 0.0060, 60_000.0, 0
for f in sorted((here / "switches").glob("*.json")):
    if os.environ.get(f.stem) == "1":
        d = json.loads(f.read_text())
        if os.environ.get(d.get("needs", f.stem)) != "1": sys.exit(f"{f.stem} needs {d['needs']}, which is off")
        step_s -= d.get("step_ms", 0) / 1000; read_per_s *= 1 + d.get("read", 0); shift += d.get("words", 0)
        if sys.argv[1] != "--check": print(f"{f.stem} ran: 1 step", flush=True)
if sys.argv[1] == "--check": sys.exit()
s = Stub(piece_s=step_s, read_per_s=read_per_s, shift=shift)
Path(sys.argv[1]).write_text(s.url)
end = time.time() + 300
while not Path(sys.argv[1] + ".stop").exists() and time.time() < end: time.sleep(0.05)
'''
LAUNCH = r'''"""launch.py ARM.env NAME : starts the engine with the settings of one arm, asks it three greedy questions, keeps the answers, stops it."""
import hashlib, json, os, subprocess, sys, time, urllib.request
from pathlib import Path
arm, name = sys.argv[1:3]
env = {**os.environ, **dict(l.split("=", 1) for l in Path(arm).read_text().splitlines() if l and l[0] != "#")}
url = Path(f"answers/{name}.url"); url.parent.mkdir(exist_ok=True)
for p in (url, Path(f"{url}.stop")): p.unlink(missing_ok=True)
server = subprocess.Popen([sys.executable, "engine/serve.py", str(url)], env=env)
while not url.exists(): time.sleep(0.05)
rows = []
for i, q in enumerate(("What is a lighthouse?", "Name three rivers.", "Add 17 and 25.")):
    body = json.dumps({"messages": [{"role": "user", "content": q}], "max_tokens": 40, "temperature": 0}).encode()
    a = json.load(urllib.request.urlopen(urllib.request.Request(url.read_text() + "/v1/chat/completions", body, {"Content-Type": "application/json"})))["choices"][0]
    rows.append({"id": f"q{i}", "prompt_sha256": hashlib.sha256(q.encode()).hexdigest(), "token_ids": [int(w[1:]) for w in a["message"]["content"].split()], "finish_reason": a["finish_reason"]})
Path(f"answers/{name}.json").write_text(json.dumps({"prompts": rows}))
print(f"{name}: 3 questions answered", flush=True)
Path(f"{url}.stop").touch(); sys.exit(server.wait())
'''
GATE = '''"""Which experts does each word go to? The k best scores of each row; of equal scores the first."""


def choose(scores, k):
    out = []
    for row in scores:
        order = sorted(range(len(row)), key=lambda i: (-row[i], i))
        out.append(order[:k])
    return out
'''
GATE_TEST = '''"""test_gate.py GATE.py : the new form against the plain one, number for number."""
import importlib.util, random, sys
spec = importlib.util.spec_from_file_location("gate", sys.argv[1]); gate = importlib.util.module_from_spec(spec); spec.loader.exec_module(gate)
draw, compared = random.Random(7), 0
for rows in (1, 2, 6):
    scores = [[draw.randrange(20) for _ in range(64)] for _ in range(rows)]     # few values, so that equal scores happen
    want = []
    for row in scores:
        left, best = list(enumerate(row)), []
        for _ in range(6):
            top = max(left, key=lambda x: (x[1], -x[0])); left.remove(top); best.append(top[0])
        want.append(best)
    got = gate.choose(scores, 6)
    if got != want: sys.exit(f"FAIL: other experts at {rows} rows")
    compared += sum(map(len, want))
print(f"EQUAL: {compared} numbers compared")
'''
FAULTS = {"test_cpu": [sys.executable, "{dir}/test_gate.py", "{src}"],
          "faults": [{"name": "last-row", "file": "gate.py", "what": "the last row is left out", "where": "cpu", "old": "for row in scores:", "new": "for row in scores[:-1]:"},
                     {"name": "equal-scores", "file": "gate.py", "what": "of equal scores the last one wins", "where": "cpu", "old": "(-row[i], i)", "new": "(-row[i], -i)"},
                     {"name": "one-expert-less", "file": "gate.py", "what": "the sixth expert is dropped", "where": "cpu", "old": "order[:k]", "new": "order[:k - 1]"}]}
IDEAS = """| Idea | From | Answers | Saves, of a typical task of 60 s |
|---|---|---|---|
| Choose the experts of a step in one program | own profile | same | 1.6 s |
| Sines and cosines once for a whole chunk | own profile | same | 0.9 s |
| Gather the keys in tiles | upstream, Apache-2.0 | same | 0.7 s |
| Hand over straight into the next board's cards | sibling build | same | 0.6 s |
| Round the sum over four cards once | own | last bit moves | 0.4 s |
| Another order of the experts | own | same | 0.3 s |
"""
# In the place of an agent: it reads its order, adds its one switch on its own branch, and writes its diary.
AGENT = r'''import re, subprocess, sys
from pathlib import Path
order = sys.stdin.read()
folder = Path(re.search(r"(\S+)/PROGRESS\.md", order)[1])
def diary(line):
    with (folder / "PROGRESS.md").open("a") as f: f.write(f"- {line}\n")
if "You go on." in order:
    sys.exit(diary("found: both write the same buffer. Next: a buffer of its own, then the three questions again"))
name, does = re.search(r"(?m)^SWITCH (\S+) (.+)$", order).groups()
Path(f"switches/{name}.json").write_text(does)
subprocess.run(["git", "add", f"switches/{name}.json"], check=True)
subprocess.run(["git", "commit", "-qm", name], check=True)
commit = subprocess.run(["git", "rev-parse", "--short=10", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
diary(f"READY {commit}: {name}, 4 of 4 laps shorter. Not tested: two chats in one step")
'''
# lane: the switch, what its answers do, one sentence, what it promises, what it does to the pretended engine
LANES = {"gate": ("ONE_GATE", "same", "The programs that choose the experts of a step are one now.", {"round": 0.40}, {"step_ms": 0.40}),
            "rope": ("ROPE_ONCE", "same", "The sines and cosines of a chunk are computed once, not in every layer.", {"read": 1.5}, {"read": 0.10}),
            "tiles": ("KEY_TILES", "same", "Keys are gathered in tiles.", {"round": 0.20}, {"step_ms": 0.20, "words": 3, "needs": "ROPE_ONCE"}),
            "hop": ("DIRECT_HOP", "same", "A step is handed straight into the next board's cards.", {"round": 0.15}, {"step_ms": 0.15}),
            "sums": ("SUM_ONCE", "moves", "The sum over the four cards is rounded once.", {"round": 0.10}, {"step_ms": 0.10})}
PAGE = """# Example-MoE on eight old cards

A text of 8,000 tokens is read at **{{read_8000_read_per_s:,.0f}} tokens a second**, prose is written at **{{write_prose_1000_0_write_per_s:,.0f}} tokens a second**
(bench of {{date}} on the machine {{machine}}; pretended, like the machine itself). Licence: {{licence}}.
"""


class Walk:
    def __init__(self, home: Path) -> None:
        self.home = home
        # Without the settings of whoever starts it: git's (a signature on every commit; the repository of a git hook), the tools', a proxy.
        own = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k not in ("KEEP", "FROZEN_DIR")}
        self.env = {**own, **stub_gh.put(home / "machine"), "VOLTA_CAMPAIGN": str(home / "campaign.json"), "CODEX_HOME": str(home / "no-codex"), "STAND_IN": str(SKILL / "tests"), "PYTHONDONTWRITEBYTECODE": "1", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1",
                    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "a builder", "GIT_AUTHOR_EMAIL": "builder@example.org", "GIT_COMMITTER_NAME": "a builder", "GIT_COMMITTER_EMAIL": "builder@example.org"}

    def words(self, command: str) -> list[str]:
        """A line as a person types it: the tools by their names."""
        return [w for x in shlex.split(command) for w in ([sys.executable, str(S / x)] if (S / x).is_file() and x.endswith(".py") else [str(S / x)] if (S / x).is_file() else [sys.executable] if x == "python3" else [x])]

    def do(self, command: str, want: int = 0, show: int = 12, says: str = "") -> str:
        print(f"$ {command}", flush=True)
        r = subprocess.run(self.words(command), cwd=self.home, env=self.env, capture_output=True, text=True, timeout=300)
        out = (r.stdout + r.stderr).replace(str(self.home) + "/", "").replace(str(self.home), ".").rstrip()
        lines = out.splitlines()
        print("\n".join(f"  {x[:330]}" for x in lines[:show]) + (f"\n  ... {len(lines) - show} more lines" if len(lines) > show else "") + (f"\n  (exit {r.returncode})" if r.returncode else ""), flush=True)
        if r.returncode != want or says not in out:
            sys.exit(f"\nTHE WALK STOPS HERE: exit {want} and the words {says!r} were expected\n{out}")
        return out

    def begin(self, command: str) -> subprocess.Popen[str]:
        print(f"$ {command} &", flush=True)
        return subprocess.Popen(self.words(command), cwd=self.home, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def write(self, name: str, text: str | dict) -> None:
        p = self.home / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text if isinstance(text, str) else json.dumps(text, indent=1) + "\n")

    def git(self, *words: str, tree: str = "engine") -> str:
        return subprocess.run(["git", "-C", str(self.home / tree), *words], env=self.env, check=True, capture_output=True, text=True).stdout.strip()


def say(title: str, text: str = "") -> None:
    print(f"\n{'=' * 4} {title} {'=' * max(4, 100 - len(title))}" + (f"\n{text}" if text else ""), flush=True)


def walk(home: Path) -> None:
    w = Walk(home)
    w.write("machine/nvidia-smi", SMI)
    (home / "machine/nvidia-smi").chmod(0o755)
    w.write("machine/kernel.log", "2030-01-01T00:00:00 host kernel: Linux starts\n")
    w.write("engine/serve.py", ENGINE)
    w.write("engine/switches/README", "one file for each switch\n")
    w.write("launch.py", LAUNCH)
    w.git("init", "-q")
    w.git("symbolic-ref", "HEAD", "refs/heads/main")
    w.git("add", "serve.py", "switches/README")
    w.git("commit", "-qm", "the engine as it serves")

    say("Stage 1: what others have, then what they do not have", "Every repository with work on this model or these cards is read first, and every row needs a verdict.")
    shutil.copy(SKILL / "templates/upstream.json", home)
    found = re.findall(r"(?m)^  (\S+)  (?:model|shared), ", w.do("upstream.py sweep", show=9, says="rows are not judged"))
    print("Then every idea with what it would save in the users' own task. Largest first; what saves nothing there is closed with its number.")
    w.write("IDEAS.md", IDEAS)
    w.do("cat IDEAS.md")

    say("Stage 2: one door to the cards, one agent an idea")
    w.do("cards.py setup campaign.json --state state --nvidia-smi machine/nvidia-smi --kernel-log 'cat machine/kernel.log'", show=1)
    d = json.loads((home / "campaign.json").read_text())
    d["cards"].update(builds=["eight", "four"], longest_s={"eight": 290, "four": 120}, drain_s=0.2, nvidia_smi=[str(home / "machine/nvidia-smi")], kernel_log=["cat", str(home / "machine/kernel.log")])
    agent = [sys.executable, str(home / "agent.py")]
    d["lanes"] = {"engine": "engine", "worktrees": "worktrees", "rules": "ORDERS.md", "level": "high", "start": agent, "go_on": agent, "tmux": ["tmux", "-S", str(home / "terminal"), "-f", "/dev/null"]}
    d["upstream"] = {"list": "upstream.json", "hours": 2}
    w.write("campaign.json", d)
    w.do("campaign.py check campaign.json", show=9)
    w.write("agent.py", AGENT)
    shutil.copy(SKILL / "templates/ORDERS.md", home)
    for b, (name, _, words, _, does) in LANES.items():
        w.write(f"lanes/{b}/BRIEF.md", f"{words}\n\nSWITCH {name} {json.dumps(does)}\n")
    print("Somebody wants to build at once:")
    w.do("lanes.py start tiles --builds attention", want=9, show=5, says="REFUSED")
    w.do("upstream.py judge 2261 in 'keys gathered in tiles: whole layer 3 % shorter here, laps'")
    w.do(f"upstream.py judge {','.join(n.removeprefix('1CatAI/1CatRT#') for n in found if not n.endswith('#2261'))} no 'written for another model; this pretended engine has none of these paths'", show=2)
    w.do("upstream.py check", says="READ AND JUDGED")
    for b in LANES:
        w.do(f"lanes.py start {b} --builds {'attention' if b == 'tiles' else 'glimmer'}", says="has begun")
    tests = [w.begin(f"cards.py run --who {b} --tag bytes -- sleep 6") for b in ("gate", "rope")] + [w.begin("cards.py run --build four --who scores --cards board --tag layer -- sleep 3")]
    time.sleep(4)
    w.do("cards.py status", show=9)
    if any(p.wait(60) for p in tests):
        sys.exit("a test at the door failed: " + "".join(p.stdout.read() for p in tests if p.stdout))

    said = ""
    while "at work: 0; ended and not closed: 5" not in said:
        time.sleep(0.2)
        said = subprocess.run(w.words("lanes.py list"), cwd=home, env=w.env, capture_output=True, text=True).stdout
    w.do("lanes.py list", says="at work: 0")

    say("Stage 3: each switch proven alone", "The lane `gate`: its test on the good form and on every form broken on purpose, each of which it must catch; then time.")
    w.write("lanes/gate/gate.py", GATE)
    w.write("lanes/gate/test_gate.py", GATE_TEST)
    w.write("lanes/gate/faults.json", FAULTS)
    w.do("make_broken.py lanes/gate/faults.json lanes/gate/broken", says="caught    one-expert-less")
    w.do("by_turns.py judge --old 341.2,341.0,341.4,341.1 --new 337.0,336.8,337.1,336.9", says="SHOWN FASTER")
    print("Another lane's idea (another order of the experts) is shorter on average, and is not shown:")
    w.do("by_turns.py judge --old 341.0,342.4,340.6,341.9 --new 340.1,341.0,341.2,340.0", says="NOT SHOWN")

    say("Stage 4: merged when finished, never launched one by one")
    rows = []
    for b, (name, group, words, saves, does) in LANES.items():
        w.do(f"git -C engine merge -q --no-edit {b}")
        w.do(f"lanes.py close {b}", says="is closed")
        rows.append({"name": name, "on": "1", "off": "0", "group": group, "by": b, "commit": w.git("rev-parse", "--short=10", b), "needs": [does["needs"]] if "needs" in does else [], "refuses": [], "libraries": {},
                     "card_mib": 40, "shown": f"lanes/{b}/PROGRESS.md", "saves_ms": {"round": 0, "turn": 0, "read": 0} | saves})
    w.write("switches.json", {"about": "everything that is on", "base": {"ENGINE_CHUNK": "4096"}, "memory": {"room_mib": 500}, "switches": rows})
    w.do("switches.py check switches.json", says="the list is whole")
    w.do("frozen_test.sh engine HEAD -- ls switches", show=8)

    say("Stage 5: everything on, launched together", "Two launches prove the whole list: first only the switches that may move the last bit, then everything on. Their greedy answers must be the same.")
    w.do("switches.py arms switches.json arms")
    w.do("switches.py dry switches.json arms -- python3 engine/serve.py --check", says="as it should")
    door = "cards.py run --who owner --cards all --seconds 60"
    w.do(f"{door} --tag moves -- python3 launch.py arms/all-on-moves.env all-on-moves", show=2)
    w.write("all-on.log", w.do(f"{door} --tag all-on -- python3 launch.py arms/all-on.env all-on", show=8))
    w.do("switches.py said switches.json arms/all-on.env all-on.log", says="5 ran")
    w.do("identity_judge.py answers/all-on-moves.json answers/all-on.json", want=1, show=6)
    print("So one of the four switches that promised the same answers does not keep it. Not one by one: by halves.")
    out = w.do("switches.py halve switches.json halving.json same")
    n = 0
    while "DECIDED" not in out:
        n += 1
        w.do(f"{door} --tag half-{n} -- python3 launch.py halving-{n}.env half-{n}", show=2)
        print(f"$ identity_judge.py answers/all-on-moves.json answers/half-{n}.json")
        same = subprocess.run(w.words(f"identity_judge.py answers/all-on-moves.json answers/half-{n}.json"), cwd=home, env=w.env, capture_output=True, text=True).returncode
        print(f"  {'PASS' if same == 0 else 'FAIL'}")
        out = w.do(f"switches.py halve switches.json halving.json {'PASS' if same == 0 else 'FAIL'}")
    if "leave out KEY_TILES." not in out:
        sys.exit("THE WALK STOPS HERE: the switch KEY_TILES should have been found")
    d = json.loads((home / "switches.json").read_text())
    d["switches"] = [x for x in d["switches"] if x["name"] != "KEY_TILES"]
    w.write("switches.json", d)
    w.do("lanes.py say tiles 'together with ROPE_ONCE your switch changes the answers from the first word on: launches all-on and half-2'", says="has begun")
    print("The lane goes on with these words, in its own thread. The other four switches go on without it.")

    say("Stage 6: one bench, on the finished build, with everybody else paused")
    w.do("switches.py arms switches.json arms", show=1)
    w.do("cards.py quiet on --why 'the formal bench'")
    w.do("cards.py run --build four --who scores --no-wait -- sleep 1", want=75)
    server = w.begin("cards.py run --who owner --cards all --timed --seconds 200 --tag bench-server -- bash -c 'set -a; . arms/all-on.env; exec python3 engine/serve.py url'".replace("exec python3", f"exec {sys.executable}"))
    while not (home / "url").exists():
        if server.poll() is not None:
            sys.exit(server.stdout.read() if server.stdout else "the server did not start")
        time.sleep(0.1)
    w.do(f"bench.py run --url {(home / 'url').read_text()} --out bench --quiet-file state/QUIET --smi '' --words 'a pretended machine' --reads 1000,8000 --turns 900 --turn-context 8000 --contexts 1000 --kinds prose,law --chats 1,2 --chat-context 1000 --answer 60", show=4)
    (home / "url.stop").touch()
    server.wait(60)
    w.do("cards.py quiet off")
    w.do("cat bench/SUMMARY.md", show=40)

    say("Stage 7: publish", "Every figure on a page comes from the bench's own file. A mark that nobody can fill, or a private name, stops the push.")
    w.write("pages/README.template.md", PAGE)
    w.write("facts.json", {"date": "2030-01-02", "machine": "kestrel"})
    w.do("fill_page.py fill pages/README.template.md bench/results.json facts.json --out release/README.md", want=1, says="NOT WRITTEN")
    w.write("facts.json", {"date": "2030-01-02", "machine": "kestrel", "licence": "Apache-2.0"})
    w.do("fill_page.py fill pages/README.template.md bench/results.json facts.json --out release/README.md")
    w.write("deny.txt", "kestrel\n")
    w.do("boundary_check.py release --deny deny.txt", want=1, show=4)
    w.write("pages/README.template.md", PAGE.replace(" on the machine {{machine}}", ""))
    w.do("fill_page.py fill pages/README.template.md bench/results.json facts.json --out release/README.md")
    w.do("boundary_check.py release --deny deny.txt", show=3)
    w.do("cat release/README.md")
    w.write("release/card.md", "Example-MoE reads at 9,999 tokens a second.\n")
    w.write("PLACES", "release/README.md | must hold | read at {{read_8000_read_per_s:,.0f}} tokens a second\nrelease/card.md | must hold | reads at {{read_8000_read_per_s:,.0f}} tokens a second\n")
    w.do("fill_page.py places PLACES bench/results.json", want=1, says="does not stand there")

    say("Stage 8: the cards go to the next build")
    w.do("cards.py healthy", show=1)
    d = json.loads((home / "campaign.json").read_text())
    d["cards"]["builds"] = ["four", "eight"]
    w.write("campaign.json", d)
    w.do("campaign.py check campaign.json", show=5)
    w.do("tail -4 state/ledger.tsv")
    print("\nEvery step ended as it should.")


if __name__ == "__main__":
    if len(sys.argv) > 2 or sys.argv[1:2] in (["-h"], ["--help"]):
        print(__doc__)
        sys.exit(2)
    if missing := [x for x in ("git", "tmux") if shutil.which(x) is None]:
        sys.exit(f"the walk-through needs {' and '.join(missing)}, and there is none here")
    if len(sys.argv) == 2:
        place = Path(sys.argv[1]).resolve()
        if place.exists() and any(place.iterdir()):
            sys.exit(f"{place} is not empty")
        place.mkdir(parents=True, exist_ok=True)
        walk(place)
        print(f"It lies in {place}")
    else:
        with tempfile.TemporaryDirectory() as t:
            walk(Path(t).resolve())
