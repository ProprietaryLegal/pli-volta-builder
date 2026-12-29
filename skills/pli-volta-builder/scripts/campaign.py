#!/usr/bin/env python3
"""campaign.py : the one settings file of a campaign (campaign.json), read once into fixed types. The other tools import it.

  campaign.py check [campaign.json]     read the file and say what is wrong with it, or print what it holds
  campaign.py builder NAME ...          a place for each builder: worktrees/NAME beside the engine (branch exp/NAME, from the engine as it is
                                        merged now) and builders/NAME beside the settings, with RULE.md, DELIVERY.json and PROGRESS.md to fill in;
                                        put the brief beside them as BRIEF.md (templates/LANE-BRIEF.md, KERNEL-BRIEF.md). What is there already
                                        stays as it is. REFUSED while `upstream.py check` does not pass: nothing of our own is built before what
                                        others have is swept, taken in, measured and improved
  campaign.py --self-test
`builder` and the self-test need git.

Every tool finds the file the same way: --campaign FILE, else the variable VOLTA_CAMPAIGN, else ./campaign.json.
templates/campaign.json explains every field; `cards.py setup` writes a first one from what the machine shows.
A field that is missing, of the wrong kind or unknown is an error with its name, never a silent default: a settings file
that is half understood would let two tests on one card.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path


class SettingsError(Exception):
    """The settings file cannot be used; the text says which field and why."""


class Refused(SettingsError):
    """The settings are right and the answer is no; the text says what is missing."""


@dataclass(frozen=True)
class CardSettings:
    boards: dict[str, tuple[int, ...]]   # cards that share fast links; a card is on exactly one board
    fast: frozenset[int]                 # cards that read memory faster than the rest (a raised memory clock), may be empty
    builds: tuple[str, ...]              # who goes first at the cards; the first owns them, the others get idle ones
    seats: int                           # how many single-card tests of one builder may stand at the cards at a time
    longest_s: dict[str, int]            # the longest one run of a build may take
    heat_stop_c: int
    empty_mib: int                       # a card with no more than this in use counts as empty
    drain_s: float                       # how long the cards may finish their work after a test was frozen
    owner_word_on_program_faults: str    # the owner's words and date, or "" (then every Xid line closes the door)
    nvidia_smi: tuple[str, ...]
    kernel_log: tuple[str, ...] | None   # None only when the file says null: then nobody looks for Xid lines, and every run says so

    @property
    def all(self) -> tuple[int, ...]:
        return tuple(sorted(c for cards in self.boards.values() for c in cards))

    def board_of(self, card: int) -> str:
        return next(name for name, cards in self.boards.items() if card in cards)


@dataclass(frozen=True)
class EngineSettings:
    worktree: Path       # where the deliveries are merged; only the owner session writes there
    libraries: Path      # frozen copies of the libraries that were delivered
    switches: Path       # the one list of everything that is switched on (scripts/switches.py)
    delivered: Path      # the record of deliveries


@dataclass(frozen=True)
class UpstreamSettings:
    list: Path           # what upstream.py reads (templates/upstream.json)
    hours: float         # how old its last reading may be when a builder starts


@dataclass(frozen=True)
class Campaign:
    file: Path
    state: Path
    cards: CardSettings
    engine: EngineSettings | None
    upstream: UpstreamSettings | None


KNOWN = {"about", "state", "cards", "engine", "upstream"}
CARD_FIELDS = {"about", "boards", "fast", "builds", "seats", "longest_s", "heat_stop_c", "empty_mib", "drain_s",
               "owner_word_on_program_faults", "nvidia_smi", "kernel_log"}
ENGINE_FIELDS = {"about", "worktree", "libraries", "switches", "delivered"}
UPSTREAM_FIELDS = {"about", "list", "hours"}


def _need(d: dict, name: str, kind: type | tuple[type, ...], where: str):
    if name not in d:
        raise SettingsError(f"{where}{name} is missing")
    value = d[name]
    if not isinstance(value, kind) or isinstance(value, bool):
        raise SettingsError(f"{where}{name} is {value!r}: another kind of value is needed")
    return value


def _unknown(d: dict, known: set[str], where: str) -> None:
    if extra := sorted(set(d) - known):
        raise SettingsError(f"{where}{extra[0]} is not a field (known: {', '.join(sorted(known))})")


def _words(value: list, name: str) -> tuple[str, ...]:
    if not value or not all(isinstance(x, str) and x for x in value):
        raise SettingsError(f"{name} is {value!r}: a list of words is needed, e.g. [\"nvidia-smi\"]")
    return tuple(value)


def _cards(d: dict) -> CardSettings:
    _unknown(d, CARD_FIELDS, "cards.")
    boards: dict[str, tuple[int, ...]] = {}
    seen: set[int] = set()
    for name, cards in _need(d, "boards", dict, "cards.").items():
        if not name.isalnum() or not isinstance(cards, list) or not cards or not all(type(c) is int and c >= 0 for c in cards):
            raise SettingsError(f"cards.boards.{name} is {cards!r}: a short name and a list of card numbers are needed")
        if twice := seen & set(cards) or (set(cards) if len(set(cards)) != len(cards) else set()):
            raise SettingsError(f"card {min(twice)} is named twice in cards.boards")
        seen |= set(cards)
        boards[name] = tuple(sorted(cards))
    if not boards:
        raise SettingsError("cards.boards names no card")
    fast = _need(d, "fast", list, "cards.")
    if not set(fast) <= seen:
        raise SettingsError(f"cards.fast names card {min(set(fast) - seen)}, which is on no board")
    builds = _words(_need(d, "builds", list, "cards."), "cards.builds")
    if len(set(builds)) != len(builds) or not all(b.replace("-", "").isalnum() and b == b.lower() for b in builds):
        raise SettingsError(f"cards.builds is {list(builds)}: different short names in small letters are needed")
    longest = _need(d, "longest_s", dict, "cards.")
    if set(longest) != set(builds) or not all(type(v) is int and v > 0 for v in longest.values()):
        raise SettingsError(f"cards.longest_s must give whole seconds for exactly these builds: {', '.join(builds)}")
    numbers = {n: _need(d, n, int, "cards.") for n in ("seats", "heat_stop_c", "empty_mib")}
    if numbers["seats"] < 1 or not 50 <= numbers["heat_stop_c"] <= 95 or numbers["empty_mib"] < 0:
        raise SettingsError(f"cards.seats, heat_stop_c or empty_mib is out of reason: {numbers}")
    drain = _need(d, "drain_s", (int, float), "cards.")
    if not 0 <= drain <= 60:
        raise SettingsError(f"cards.drain_s is {drain}: 0 to 60 seconds")
    if "kernel_log" not in d:
        raise SettingsError("cards.kernel_log is missing (write null if nobody may read the kernel's log here)")
    log = d["kernel_log"]
    return CardSettings(boards, frozenset(fast), builds, numbers["seats"], dict(longest), numbers["heat_stop_c"], numbers["empty_mib"], float(drain),
                        _need(d, "owner_word_on_program_faults", str, "cards.").strip(), _words(_need(d, "nvidia_smi", list, "cards."), "cards.nvidia_smi"),
                        None if log is None else _words(log, "cards.kernel_log"))


def load(path: str | os.PathLike[str] | None = None) -> Campaign:
    file = Path(path or os.environ.get("VOLTA_CAMPAIGN") or "campaign.json").expanduser().resolve()
    try:
        d = json.loads(file.read_text())
    except FileNotFoundError:
        raise SettingsError(f"no settings file {file}: write one with `cards.py setup {file.name} --state FOLDER`, or name it with --campaign") from None
    except ValueError as e:
        raise SettingsError(f"{file} is not JSON: {e}") from None
    if not isinstance(d, dict):
        raise SettingsError(f"{file} does not hold one JSON object")
    _unknown(d, KNOWN, "")

    def place(text: str) -> Path:
        p = Path(text).expanduser()
        return p if p.is_absolute() else file.parent / p

    engine = None
    if d.get("engine") is not None:
        e = _need(d, "engine", dict, "")
        _unknown(e, ENGINE_FIELDS, "engine.")
        engine = EngineSettings(*(place(_need(e, n, str, "engine.")) for n in ("worktree", "libraries", "switches", "delivered")))
    upstream = None
    if d.get("upstream") is not None:
        u = _need(d, "upstream", dict, "")
        _unknown(u, UPSTREAM_FIELDS, "upstream.")
        upstream = UpstreamSettings(place(_need(u, "list", str, "upstream.")), float(_need(u, "hours", (int, float), "upstream.")))
        if not 0 < upstream.hours <= 24:
            raise SettingsError(f"upstream.hours is {upstream.hours:g}: more than 0 and at most 24, for others work while we do")
    return Campaign(file, place(_need(d, "state", str, "")), _cards(_need(d, "cards", dict, "")), engine, upstream)


def utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def write_whole(path: Path, text: str) -> None:
    """A reader sees the old file or the new one, never half of one."""
    new = path.with_name(f".{path.name}.{os.getpid()}.new")
    new.write_text(text)
    os.replace(new, path)


def ledger(c: Campaign, event: str, cards: str, who: str, words: str) -> None:
    """One line for everything that happens at the cards; many programs append at once, so each line is one write."""
    c.state.mkdir(parents=True, exist_ok=True)
    line = f"{utc()}\t{event}\t{cards}\t{who}\t{' '.join(words.split())}\n"
    fd = os.open(c.state / "ledger.tsv", os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o664)
    try:
        os.write(fd, line.encode())
    finally:
        os.close(fd)


def git(where: Path, *words: str) -> subprocess.CompletedProcess[str]:
    if shutil.which("git") is None:
        raise SettingsError("this needs git, and there is none here")
    return subprocess.run(["git", "-C", str(where), *words], capture_output=True, text=True)


def own_git() -> None:
    """First of all in a self-test that makes commits: git without the settings of whoever runs it (a signature on every commit, hooks, a
    name for the first branch), and in no repository but the test's own, also when a git hook started the test."""
    if shutil.which("git") is None:
        sys.exit("this self-test needs git, and there is none here")
    for name in [n for n in os.environ if n.startswith("GIT_")]:
        del os.environ[name]
    os.environ.update({"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
    os.environ.update({f"GIT_{who}_{what}": words for who in ("AUTHOR", "COMMITTER") for what, words in (("NAME", "t"), ("EMAIL", "t@example.org"))})


def upstream_first(c: Campaign) -> None:
    """Nothing of our own is built before what others have is read, taken in and judged."""
    if c.upstream is None:
        raise Refused("no builder: the settings have no `upstream` part, so nobody knows what others have built already (templates/campaign.json, templates/upstream.json)")
    r = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "upstream.py"), "check", "--list", str(c.upstream.list), "--hours", str(c.upstream.hours)], capture_output=True, text=True)
    if r.returncode:
        raise Refused(f"no builder before what others have is swept and judged (upstream.py check, exit {r.returncode}):\n{(r.stdout + r.stderr).rstrip()}")


def builder(c: Campaign, name: str) -> str:
    if c.engine is None:
        raise SettingsError("the settings have no `engine` part: a builder's worktree is made from engine.worktree")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise SettingsError(f"a builder's name has small letters, numbers and -, not {name!r}")
    tree, folder = c.engine.worktree.parent / "worktrees" / name, c.file.parent / "builders" / name

    def done(where: Path, *words: str) -> str:
        if (r := git(where, *words)).returncode:
            raise SettingsError(f"{name}: git {words[0]} in {where}: {r.stderr.strip()[-300:]}")
        return r.stdout.strip()

    if not tree.exists():
        done(c.engine.worktree, "worktree", "add", "-b", f"exp/{name}", str(tree), "HEAD")
    branch, commit = done(tree, "rev-parse", "--abbrev-ref", "HEAD"), done(tree, "rev-parse", "--short=10", "HEAD")
    folder.mkdir(parents=True, exist_ok=True)
    templates = Path(__file__).resolve().parent.parent / "templates"
    delivery = json.loads((templates / "DELIVERY.json").read_text()) | {"builder": name}
    progress = (templates / "PROGRESS.md").read_text().replace("<name>", name) + f"\n- {utc()} begun: {tree}, branch {branch}, from {commit}\n"
    for page, text in (("RULE.md", (templates / "RULE.md").read_text()), ("DELIVERY.json", json.dumps(delivery, indent=2) + "\n"), ("PROGRESS.md", progress)):
        if not (folder / page).exists():
            (folder / page).write_text(text)
    return f"{name}: {folder}, engine in {tree} (branch {branch} at {commit})"


EXAMPLE = {"state": "state", "cards": {"boards": {"A": [0, 1, 2, 3], "B": [4, 5]}, "fast": [4, 5], "builds": ["main", "second"], "seats": 3,
           "longest_s": {"main": 290, "second": 120}, "heat_stop_c": 80, "empty_mib": 50, "drain_s": 5, "owner_word_on_program_faults": "",
           "nvidia_smi": ["nvidia-smi"], "kernel_log": None}, "upstream": {"list": "upstream.json", "hours": 2}}


def self_test() -> int:
    own_git()
    bad = 0
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "campaign.json"

        def says(change, want: str) -> None:
            nonlocal bad
            d = json.loads(json.dumps(EXAMPLE))
            change(d)
            file.write_text(json.dumps(d))
            try:
                c = load(file)
                got = f"cards {c.cards.all} board of 4 {c.cards.board_of(4)}"
            except SettingsError as e:
                got = str(e)
            ok = want in got
            bad += not ok
            print(("ok   " if ok else "FAIL ") + got[:110])

        says(lambda d: None, "cards (0, 1, 2, 3, 4, 5) board of 4 B")
        says(lambda d: d["cards"].pop("fast"), "cards.fast is missing")
        says(lambda d: d["cards"]["boards"].update(B=[3, 4]), "card 3 is named twice")
        says(lambda d: d["cards"].update(fast=[9]), "names card 9")
        says(lambda d: d["cards"].update(heat=70), "cards.heat is not a field")
        says(lambda d: d["cards"].update(seats=True), "cards.seats is True")
        says(lambda d: d["cards"]["longest_s"].pop("second"), "exactly these builds: main, second")
        says(lambda d: d["cards"].pop("kernel_log"), "write null")
        says(lambda d: d.update(engine={"worktree": "w"}), "engine.libraries is missing")
        says(lambda d: d["upstream"].update(hours=200), "upstream.hours is 200")
        try:
            load(Path(folder) / "none.json")
            bad += 1
        except SettingsError as e:
            print("ok   " + str(e)[:40] + "...")
        home = Path(folder) / "place"
        (home / "engine").mkdir(parents=True)
        for words in (["init", "-q"], ["commit", "-q", "--allow-empty", "-m", "the engine"]):
            git(home / "engine", *words).check_returncode()
        file = home / "campaign.json"
        file.write_text(json.dumps(EXAMPLE | {"engine": {"worktree": "engine", "libraries": "l", "switches": "s.json", "delivered": "D.md"}}))
        builder(load(file), "gate")
        (home / "builders/gate/RULE.md").write_text("the rule of the gate")
        builder(load(file), "gate")
        branch = git(home / "worktrees/gate", "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        ok = branch == "exp/gate" and (home / "builders/gate/RULE.md").read_text() == "the rule of the gate" and json.loads((home / "builders/gate/DELIVERY.json").read_text())["builder"] == "gate"
        bad += not ok
        print(("ok   " if ok else "FAIL ") + "a builder's place is made once; a second call leaves what the builder wrote")
        page = (home / "builders/gate/PROGRESS.md").read_text()
        ok = re.fullmatch(r"(?s)# gate: .+\n## Now\n.+\n## Tried\n.+\n## Log\n\n- 20\S+Z begun: \S+/worktrees/gate, branch exp/gate, from [0-9a-f]{10}\n", page) is not None
        bad += not ok
        print(("ok   " if ok else "FAIL ") + "PROGRESS.md has a place for what is true now, for what was tried, and its first line in the log" + ("" if ok else f":\n{page}"))
        path, os.environ["PATH"] = os.environ["PATH"], ""
        try:
            got = builder(load(file), "rope")
        except SettingsError as e:
            got = str(e)
        os.environ["PATH"] = path
        ok = "needs git" in got
        bad += not ok
        print(("ok   " if ok else "FAIL ") + f"where git is missing it says so: {got}")
    print("campaign self-test:", "PASS" if not bad else f"{bad} FAILED")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        return self_test()
    if not argv or argv[0] not in ("check", "builder") or (argv[0] == "check" and len(argv) > 2) or (argv[0] == "builder" and len(argv) < 2):
        print(__doc__)
        return 2
    try:
        if argv[0] == "builder":
            c = load()
            upstream_first(c)
            for name in argv[1:]:
                print(builder(c, name))
            return 0
        c = load(argv[1] if len(argv) == 2 else None)
    except SettingsError as e:
        print(f"{'REFUSED' if isinstance(e, Refused) else 'NOT USABLE'}: {e}")
        return 1
    print(f"{c.file}\nstate   {c.state}\nboards  " + "; ".join(f"{n}: {', '.join(map(str, v))}" for n, v in c.cards.boards.items()))
    print(f"builds  {' then '.join(c.cards.builds)}\nfaults  " + (f"go on after a program's own fault ({c.cards.owner_word_on_program_faults})" if c.cards.owner_word_on_program_faults else "every new Xid line closes the door until the owner opens it"))
    print("engine  " + (f"{c.engine.worktree}, switches in {c.engine.switches}" if c.engine else "not set (needed by take_delivery.py)"))
    print("others  " + (f"{c.upstream.list}, read within {c.upstream.hours:g} hours before a builder starts" if c.upstream else "not set (needed by `builder`)"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
