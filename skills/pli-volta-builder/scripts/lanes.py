#!/usr/bin/env python3
"""lanes.py : the agents of a campaign: begin one, tell it something, see how all of them stand, close what has ended.

  lanes.py start NAME --builds WORDS | --takes-in WHAT | --builds-nothing   [--level max] [--hours H]
      Begins an agent on lanes/NAME/BRIEF.md, in a tmux session `lane-NAME` that outlives your own (`tmux attach -t lane-NAME` looks on). Its order
      is the rules of all (`rules` in the settings), then its brief. A lane that has ended begins afresh, in the tree it had.
        --builds attention,gemm   builds something of our own about these words. Refused until everything that others have about them is swept and
                                  judged (`upstream.py check --about ...`): nothing is built that somebody has already
        --takes-in WHAT           brings in what others have, measures and improves it: which (owner/repository#number)
        --builds-nothing          reads, checks, writes pages; it gets no worktree
        --hours 8                 a long job: fresh sessions one after another, by rounds.py, until lanes/NAME/STOP is there or the hours are over
  lanes.py say NAME WORDS | FILE
      An order from you. While the lane works it goes into its diary as a line `OWNER: ...`; every lane is told to look there before each new step.
      Has it ended, then it goes on with this, in the thread it had; one that was closed is opened again
  lanes.py list [--all]
      Every lane that is not closed: its run, how it stands, its last sign of life, the last line of its diary or, where it went wrong, its last
      words; and what is left of the week's allowance, as far as Codex has written it down. --all: the closed ones too
  lanes.py close NAME [--lost WHY] [--drop-ignored]
      Takes the worktree of a lane that has ended away; its branch and its folder stay. Refused while something there is not committed, or not merged
      into the engine; --lost WHY closes a lane whose work is not wanted. Refused too while files lie there that git ignores (built libraries,
      recordings): move what you want to keep; --drop-ignored lets the rest go

A lane is a folder beside the settings: BRIEF.md (its order, written by you before the start), PROGRESS.md (its diary; templates/PROGRESS.md is its first
form), run-1.out, run-2.out ... (all it said), run-1.end (how that run ended). One that builds has a worktree and a branch of its name.
Settings: the part `lanes` of campaign.json (templates/campaign.json has the words for Codex and for Claude Code). In them {worktree}, {folder}, {level}
and {thread} are filled in. Nobody is there to be asked, so the command itself allows what the job needs.
Exit: 0 done; 9 refused, and why; 2 usage. Needs tmux and git. Linux only.
"""
from __future__ import annotations

import argparse
import contextlib
import ctypes
import fcntl
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # Python leaves it out where PYTHONSAFEPATH is set
from campaign import Campaign, LaneSettings, SettingsError, load, utc, write_whole

HERE = Path(__file__).resolve().parent
THREAD = re.compile(r'"(?:thread_id|session_id)"\s*:\s*"([^"]+)"')       # as Codex and as Claude Code name it in what they print
ROUNDS = {0: "FINISHED", 75: "NOT FINISHED", 1: "BROKEN OFF"}            # what rounds.py means by its exit code
ORDER = """{rules}

You are the lane `{name}`. You work in {cwd}{branch}. Your diary is {folder}/PROGRESS.md: a line with `date -u` after every finished step, and
"Now" written anew whenever you stop, so that somebody who knows nothing can go on. A line there that begins with OWNER comes from the session that gave
you this order; it changes the order, and the newest line governs. Read the end of that page before each new step, and write a line when you have done
what it says. When all is done the last line is `READY <commit>` and what was not tested.

Your order:

{brief}"""


class Refused(Exception):
    """The answer is no; the text says why."""


@dataclass(frozen=True)
class Lane:
    c: Campaign
    settings: LaneSettings
    name: str

    @property
    def folder(self) -> Path:
        return self.c.file.parent / "lanes" / self.name

    @property
    def tree(self) -> Path:
        return self.settings.worktrees / self.name

    @property
    def kind(self) -> dict:
        return json.loads((self.folder / "lane.json").read_text())

    @property
    def cwd(self) -> Path:
        return self.tree if self.tree.exists() else self.folder

    @property
    def run(self) -> int:
        """The number of its last run; 0: there was none."""
        return max((int(p.name[4:-9]) for p in self.folder.glob("run-*.order.md")), default=0)

    def page(self, end: str) -> Path:
        return self.folder / f"run-{self.run}.{end}"

    @property
    def works(self) -> bool:
        """The kernel lets go of the lock when its holder ends, however it ends."""
        with contextlib.suppress(FileNotFoundError), (self.folder / "lock").open() as f:
            try:
                fcntl.flock(f, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                return True
        return False


def lane(c: Campaign, name: str, there: bool = True) -> Lane:
    if c.lanes is None:
        raise Refused("the settings have no `lanes` part (templates/campaign.json)")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise Refused(f"a lane's name has small letters, numbers and -, not {name!r}")
    x = Lane(c, c.lanes, name)
    if there and not x.run:
        raise Refused(f"no lane {name} has begun (lanes.py list)")
    return x


def lanes(c: Campaign) -> list[Lane]:
    return [x for p in sorted((c.file.parent / "lanes").glob("*/lane.json")) if (x := lane(c, p.parent.name, there=False)).run]


def git(where: Path, *words: str) -> str:
    r = subprocess.run(["git", "-C", str(where), *words], capture_output=True, text=True)
    if r.returncode:
        raise Refused(f"git {words[0]} in {where}: {r.stderr.strip()[-300:]}")
    return r.stdout.strip()


# ---- a run: one session of the agent, or one row of rounds ------------------------------------------------------------------------------------------

def follow(x: Lane, words: list[str]) -> int:
    """In the lane's own terminal: gives the agent its order, keeps what it says, writes down how it ended."""
    lock = (x.folder / "lock").open("w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    began = utc()
    x.page("began").write_text(began + "\n")

    def with_us() -> None:                  # if this process is gone the agent goes too, and is not left alone with nobody who writes down its end
        ctypes.CDLL(None).prctl(1, signal.SIGTERM, 0, 0, 0)
    with x.page("order.md").open("rb") as order, x.page("out").open("wb") as said:
        try:
            agent = subprocess.Popen(words, cwd=x.cwd, stdin=order, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, preexec_fn=with_us)
        except OSError as e:                # its name is wrong, or it does not stand in the PATH that tmux knows
            said.write(f"the agent could not be started: {e}\n".encode())
            code = 127
        else:
            assert agent.stdout
            for line in agent.stdout:
                said.write(line)
                said.flush()
                sys.stdout.buffer.write(line)
                sys.stdout.flush()
            code = agent.wait()
    write_whole(x.page("end"), json.dumps({"code": code, "began": began, "ended": utc()}) + "\n")
    return code


def begin(x: Lane, order: str, command: tuple[str, ...], level: str) -> None:
    """Writes the order down and starts the run in tmux; comes back when it has really begun."""
    if not shutil.which(x.settings.tmux[0]):
        raise Refused(f"there is no {x.settings.tmux[0]} here; a lane needs a terminal that outlives yours")
    thread = ""
    if any("{thread}" in w for w in command):
        said = "".join((x.folder / f"run-{n}.out").read_text(errors="replace") for n in range(1, x.run + 1) if (x.folder / f"run-{n}.out").exists())
        if not (found := THREAD.findall(said)):
            raise Refused(f"nothing that {x.name} printed names its thread; `lanes.py start` begins it afresh")
        thread = found[-1]
    (x.folder / f"run-{x.run + 1}.order.md").write_text(order)
    fill = {"{worktree}": str(x.cwd), "{folder}": str(x.folder), "{level}": level, "{thread}": thread}
    words = [re.sub("|".join(map(re.escape, fill)), lambda m: fill[m[0]], w) for w in command]
    hours = x.kind["hours"]
    if hours:
        words = [sys.executable, str(HERE / "rounds.py"), str(x.folder), "--hours", str(hours), "--in", str(x.cwd), "--", *words]
    me = [sys.executable, str(Path(__file__).resolve()), "--campaign", str(x.c.file), "follow", x.name, "--", *words]
    r = subprocess.run([*x.settings.tmux, "new-session", "-d", "-s", f"lane-{x.name}", "-c", str(x.cwd), shlex.join(me)], capture_output=True, text=True)
    if r.returncode:
        x.page("order.md").unlink()         # nothing ran, so there was no run
        raise Refused(f"tmux did not begin: {r.stderr.strip()}")
    until = time.monotonic() + 30
    while not x.page("began").exists():     # tmux says yes also when its command could not start
        if time.monotonic() > until:
            raise Refused(f"tmux began, and nothing runs after 30 s: try the command yourself: {shlex.join(words)}")
        time.sleep(0.05)
    print(f"{x.name}: run {x.run} has begun in {x.cwd}; look on with: {shlex.join([*x.settings.tmux, 'attach', '-t', f'lane-{x.name}'])}")


def start(x: Lane, builds: str, takes_in: str, level: str, hours: float | None) -> None:
    if x.works:
        raise Refused(f"{x.name} works; `lanes.py say {x.name} ...` reaches it")
    if not (x.folder / "BRIEF.md").is_file():
        raise Refused(f"{x.folder / 'BRIEF.md'} is missing: a lane begins with its order (templates/LANE-BRIEF.md, KERNEL-BRIEF.md)")
    if not x.settings.rules.is_file():
        raise Refused(f"{x.settings.rules} is missing: the rules of all lanes (templates/ORDERS.md)")
    if builds:
        others_first(x.c, builds)
    if builds or takes_in:
        plant(x)
    (x.folder / "CLOSED").unlink(missing_ok=True)
    write_whole(x.folder / "lane.json", json.dumps({"builds": builds, "takes_in": takes_in, "level": level, "hours": hours, "from": git(x.settings.engine, "rev-parse", "HEAD") if x.tree.exists() else ""}) + "\n")
    diary = x.folder / "PROGRESS.md"
    if not diary.exists():
        diary.write_text((HERE.parent / "templates/PROGRESS.md").read_text().replace("<name>", x.name) + f"\n- {utc()} begun in {x.cwd}\n")
    order = ORDER.format(rules=x.settings.rules.read_text().rstrip(), name=x.name, cwd=x.cwd, branch=f", a worktree on the branch `{x.name}`" if x.tree.exists() else "", folder=x.folder, brief=(x.folder / "BRIEF.md").read_text())
    if hours:           # rounds.py gives each session its own order and names the brief; the rules reach them through it
        rules = x.folder / "RULES.md"
        rules.write_text(order[: order.index("\nYour order:\n")] + "\n")
        brief = x.folder / "BRIEF.md"
        if str(rules) not in brief.read_text():
            brief.write_text(f"Read {rules} first; it binds you.\n\n" + brief.read_text())
    begin(x, order, x.settings.start, level)


def plant(x: Lane) -> None:
    """Its worktree, on the branch of its name; the branch begins where the engine stands now, if it is not there yet."""
    if not x.tree.exists():
        known = subprocess.run(["git", "-C", str(x.settings.engine), "rev-parse", "-q", "--verify", f"refs/heads/{x.name}"], capture_output=True).returncode == 0
        git(x.settings.engine, "worktree", "add", str(x.tree), *([x.name] if known else ["-b", x.name, "HEAD"]))


def others_first(c: Campaign, words: str) -> None:
    """Nothing of our own is built before what others have about it is read, taken in and judged."""
    if c.upstream is None:
        raise Refused("nobody builds: the settings have no `upstream` part, so nobody knows what others have built already (templates/campaign.json, templates/upstream.json)")
    r = subprocess.run([sys.executable, str(HERE / "upstream.py"), "check", "--about", words, "--list", str(c.upstream.list), "--hours", str(c.upstream.hours)], capture_output=True, text=True)
    if r.returncode:
        raise Refused(f"nobody builds before what others have about {words} is swept and judged (upstream.py check --about {words}, exit {r.returncode}):\n{(r.stdout + r.stderr).rstrip()}")
    print("".join(line for line in r.stdout.splitlines(True) if line.startswith("no row of ")), end="")


def say(x: Lane, words: str) -> None:
    file = Path(words).expanduser()
    is_file = len(words) < 400 and file.is_file()
    text = file.read_text() if is_file else words
    if (x.folder / "CLOSED").exists():
        if x.kind["builds"] or x.kind["takes_in"]:
            plant(x)
        (x.folder / "CLOSED").unlink()
    with (x.folder / "PROGRESS.md").open("a") as f:
        f.write(f"- {utc()} OWNER: {f'read {file.resolve()} whole and do what it says' if is_file else ' '.join(words.split())}\n")
    if x.works:
        print(f"{x.name} works; the line stands in its diary, and it looks there before each new step")
    elif x.kind["hours"]:
        begin(x, text, x.settings.start, x.kind["level"])
    else:
        begin(x, f"You go on. Read the end of {x.folder}/PROGRESS.md first: every line of OWNER there that has no answer binds you.\n\n{text}\n", x.settings.go_on, x.kind["level"])


# ---- how they stand ---------------------------------------------------------------------------------------------------------------------------------

def ago(seconds: float) -> str:
    return f"{seconds / 60:.0f} min" if seconds < 5400 else f"{seconds / 3600:.1f} h" if seconds < 48 * 3600 else f"{seconds / 86400:.0f} days"


def last_words(page: Path) -> str:
    """The last line of what an agent printed; of a line of JSON the longest text in it."""
    for line in reversed(page.read_text(errors="replace").splitlines() if page.exists() else []):
        if line.strip():
            texts = re.findall(r'"(?:message|text|error|result)"\s*:\s*"((?:[^"\\]|\\.)+)"', line)
            return max(texts, key=len) if texts else line.strip()
    return "it said nothing"


def diary(x: Lane) -> tuple[str, bool]:
    """Its last line, and whether an order in it stands without an answer."""
    page = x.folder / "PROGRESS.md"
    lines = [line.strip() for line in (page.read_text(errors="replace").splitlines() if page.exists() else []) if line.strip()]
    return (re.sub(r"^- ", "", lines[-1]) if lines else ""), bool(lines) and " OWNER: " in lines[-1]


def standing(x: Lane) -> tuple[str, str]:
    """Its state, and the words that belong to it."""
    if (x.folder / "CLOSED").exists():
        return "closed", (x.folder / "CLOSED").read_text().strip()
    line, waits = diary(x)
    note = f"{'order not answered: ' if waits else ''}{line}"
    if x.works:
        return f"works {ago(time.time() - x.page('began').stat().st_mtime)}", note
    if not x.page("end").exists():
        return "DIED", f"no end was written down; {last_words(x.page('out'))}"
    code = json.loads(x.page("end").read_text())["code"]
    if x.kind["hours"]:
        return ROUNDS.get(code, f"ENDED {code}"), note if code == 0 else last_words(x.page("out"))
    return ("ended", note) if code == 0 else (f"ENDED {code}", last_words(x.page("out")))


def show(c: Campaign, every: bool) -> None:
    rows = []
    for x in lanes(c):
        state, words = standing(x)
        if state == "closed" and not every:
            continue
        signs = [p.stat().st_mtime for p in (x.page("out"), x.page("end"), x.folder / "PROGRESS.md") if p.exists()]
        rows.append((x.name, str(x.run), state, ago(time.time() - max(signs)), " ".join(words.split())[:150]))
    if rows:
        wide = [max(len(r[i]) for r in [("lane", "run", "how it stands", "last sign"), *rows]) + 2 for i in range(4)]
        for r in [("lane", "run", "how it stands", "last sign", "its last line"), *rows]:
            print("".join(w.ljust(n) for w, n in zip(r, wide)) + r[4])
    states = [r[2] for r in rows if r[2] != "closed"]
    work, done = sum(s.startswith("works") for s in states), sum(s in ("ended", "FINISHED") for s in states)
    print(f"at work: {work}; ended and not closed: {done}; gone wrong: {len(states) - work - done}")
    if left := allowance():
        print(left)


def allowance() -> str:
    """Codex writes what is used of its hours and days into the record of every session; the newest one counts. Nothing is there: nothing is said."""
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "sessions"
    days = sorted(home.glob("2*/*/*"))[-2:]
    for page in sorted((p for d in days for p in d.glob("rollout-*.jsonl")), key=lambda p: p.stat().st_mtime, reverse=True)[:20]:
        for line in reversed(page.read_text(errors="replace").splitlines()):
            if '"rate_limits"' not in line:
                continue
            found = re.search(r'"rate_limits"\s*:\s*(\{.*)', line)
            limits = json.JSONDecoder().raw_decode(found[1])[0] if found else {}
            said = []
            for part in (limits.get("primary"), limits.get("secondary")):
                if part:
                    minutes = part["window_minutes"]
                    said.append(f"{part['used_percent']:.0f} % of its {f'{minutes / 1440:.0f} days' if minutes >= 1440 else f'{minutes / 60:.0f} hours'} used, as of {time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime(page.stat().st_mtime))}; they begin anew in {(part['resets_at'] - time.time()) / 3600:.0f} hours")
            if said:
                return "codex: " + "; ".join(said)
    return ""


def close(x: Lane, lost: str, drop_ignored: bool) -> None:
    if x.works:
        raise Refused(f"{x.name} still works; `lanes.py say {x.name} ...` may tell it to end")
    if x.tree.exists():
        if loose := git(x.tree, "status", "--porcelain"):
            raise Refused(f"not committed in {x.tree}:\n{loose}")
        if (ahead := int(git(x.settings.engine, "rev-list", "--count", f"HEAD..{x.name}"))) and not lost:
            raise Refused(f"its branch has {ahead} commit{'s' * (ahead > 1)} that the engine has not: merge them, or close it with --lost WHY")
        if (ignored := git(x.tree, "status", "--porcelain", "--ignored")) and not drop_ignored:
            raise Refused(f"git ignores these in {x.tree}, and they would go with it:\n{ignored}\nMove what you want to keep; --drop-ignored lets the rest go")
        git(x.settings.engine, "worktree", "remove", str(x.tree))
    write_whole(x.folder / "CLOSED", f"{utc()}{f', its work is not in the engine: {lost}' if lost else ''}\n")
    print(f"{x.name} is closed; its branch and {x.folder} stay")


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    p = argparse.ArgumentParser(description="The agents of a campaign. The full text: lanes.py without arguments.")
    p.add_argument("--campaign", help="the settings file (default $VOLTA_CAMPAIGN or ./campaign.json)")
    sub = p.add_subparsers(dest="do", required=True)
    a = sub.add_parser("start")
    a.add_argument("name")
    what = a.add_mutually_exclusive_group(required=True)
    what.add_argument("--builds", default="")
    what.add_argument("--takes-in", default="")
    what.add_argument("--builds-nothing", action="store_true")
    a.add_argument("--level", default="")
    a.add_argument("--hours", type=float)
    a = sub.add_parser("say")
    a.add_argument("name")
    a.add_argument("words")
    a = sub.add_parser("list")
    a.add_argument("--all", action="store_true")
    a = sub.add_parser("close")
    a.add_argument("name")
    a.add_argument("--lost", default="")
    a.add_argument("--drop-ignored", action="store_true")
    sub.add_parser("follow").add_argument("name")
    cut = argv.index("--") if "--" in argv else len(argv)        # what comes after it is the agent's; argparse of some Pythons keeps the -- and of others not
    o = p.parse_args(argv[:cut])
    try:
        c = load(o.campaign)
        if o.do == "list":
            show(c, o.all)
        elif o.do == "follow":
            return follow(lane(c, o.name), argv[cut + 1:])
        elif o.do == "start":
            if not (o.builds.strip() or o.takes_in.strip() or o.builds_nothing):
                raise Refused("--builds and --takes-in need words")
            start(x := lane(c, o.name, there=False), o.builds.strip(), o.takes_in.strip(), o.level or x.settings.level, o.hours)
        elif o.do == "say":
            say(lane(c, o.name), o.words)
        else:
            close(lane(c, o.name), o.lost.strip(), o.drop_ignored)
        return 0
    except (Refused, SettingsError) as e:
        print(f"REFUSED: {e}")
        return 9


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
