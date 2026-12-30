#!/usr/bin/env python3
"""switches.py : the one list of everything that is switched on, and the launches that follow from it.

  switches.py check  switches.json              is the list whole? names, needs, conflicts, libraries, card memory; sums what was promised
  switches.py arms   switches.json OUTDIR       writes the settings of the launches: base.env, all-on-moves.env, all-on.env
  switches.py dry    switches.json OUTDIR -- COMMAND ...    before the first launch, on processors: your engine's own start check on each of them
  switches.py table  switches.json              the list as a table for a report or a page
  switches.py said   switches.json ARM.env SERVER.log    after a launch: which switches that were on did the log not see at work?
  switches.py halve  switches.json STATE.json [all|same|moves]      a launch with everything on failed: begin, with these as suspects
  switches.py halve  switches.json STATE.json PASS|FAIL             the result of the launch it named; it names the next one
  switches.py --self-test

switches.json (templates/switches.json shows one):
  {"base": {"ENGINE_SETTING": "1"},             what serves today; every launch has it
   "memory": {"room_mib": 1200},                what a card has left under the owner's line with base alone
   "switches": [
     {"name": "FAST_GATE", "on": "1", "off": "0", "group": "same", "by": "gate", "commit": "1a2b3c4",
      "needs": ["SMALL_COPY"], "refuses": ["OLD_GATE"], "libraries": {"lib/fast_gate.so": "<sha256>"}, "card_mib": 12,
      "shown": "reports/gate.md", "saves_ms": {"round": 0.12, "turn": 0, "read": 0}}]}

THE TWO GROUPS are what lets one pair of launches prove a whole list:
  same     the answers stay what they were to the last bit (the same sums in the same order)
  moves    the last bit moves, or other drafts are accepted: the answers may differ from yesterday's though no worse
all-on-moves.env has only `moves` and is launched first: its answers are the measure, and it is the way back when the next launch
fails. all-on.env has both. Greedy answers of the two must be equal word for word: that one pair shows that every `same` switch keeps
its promise, also together. `moves` switches are judged by closeness and by scores, all at once.

DRY. A launch that the engine refuses costs as much as one that shows something. COMMAND is run once for each launch file in OUTDIR, with
its settings and no card to be seen; exit 0 means that it would start. Take the check that goes furthest: one that reads the settings
only is blind to what a worker asks for when the weights are on their way. So `dry` also gives it a launch with one needed switch
off, which it must refuse, and opens every library of the list the way a worker does (with all its symbols).

SAID. A switch that is on and never reached gives nothing and harms nothing, so no test of answers finds it. Rule for builders: one
line in the server's log at the first real work, the switch's own name and then the word ran: "FAST_GATE ran: 6 rows". `said` puts
every switch of the launch into one of three: ran; named, but never at work; silent.

HALVING. Suspects: `same` when the pair's answers differ, `moves` when closeness or scores fail, `all` when the launch does not
start or stops. It switches half of the suspects on. When that passes they stay on, and half of the others comes to them; when it
fails, half of them goes. So 32 switches take five launches, for one culprit and for two that fail only together, and a sixth shows
that everything else passes. When it does not, there is another culprit and the search goes on: two that each fail alone take up to
twelve. What was blamed without need is given back at the end. What a switch needs is on with it, what needs a switch that is out is
out too. Everything is remembered in STATE.json, which is the record; no launch is made twice. PASS or FAIL is the answer of the
check that failed before, the same check every time; a launch that could not decide is made again.

Exit: 0 all right, 1 something is wrong or not seen, 2 usage, 3 INCONCLUSIVE: a list without a switch (`check`, `arms`), or a launch
in which none was on (`said`).
"""
from __future__ import annotations

import hashlib
import itertools
import json
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # Python leaves it out where PYTHONSAFEPATH is set
from campaign import utc, write_whole


class ListError(Exception):
    """The list cannot be launched as it stands; the text names the switch and the reason."""


@dataclass(frozen=True)
class Switch:
    name: str
    on: str
    off: str
    group: str
    by: str
    commit: str
    needs: tuple[str, ...]
    refuses: tuple[str, ...]
    libraries: dict[str, str]
    card_mib: float
    shown: str
    saves_ms: dict[str, float]


@dataclass(frozen=True)
class Switches:
    file: Path
    base: dict[str, str]
    room_mib: float
    all: tuple[Switch, ...]

    def named(self, name: str) -> Switch:
        return next(s for s in self.all if s.name == name)


FIELDS = {"name", "on", "off", "group", "by", "commit", "needs", "refuses", "libraries", "card_mib", "shown", "saves_ms"}


def parse(d: dict, file: Path) -> Switches:
    if set(d) - {"about", "base", "memory", "switches"} or not {"base", "memory", "switches"} <= set(d):
        raise ListError(f"{file} needs base, memory and switches, and nothing else")
    got = []
    for row in d["switches"]:
        name = row.get("name", "(a row without a name)")
        if missing := sorted(FIELDS - set(row)):
            raise ListError(f"{name}: {missing[0]} is missing (write it even when it is empty)")
        if extra := sorted(set(row) - FIELDS):
            raise ListError(f"{name}: {extra[0]} is not a field")
        if row["group"] not in ("same", "moves"):
            raise ListError(f"{name}: the group is {row['group']!r}; same (the answers stay to the last bit) or moves")
        if not all(isinstance(row[k], str) and row[k] for k in ("name", "on", "off", "by", "commit", "shown")) or row["on"] == row["off"]:
            raise ListError(f"{name}: name, on, off, by, commit and shown are words, and on differs from off")
        got.append(Switch(**{**row, "needs": tuple(row["needs"]), "refuses": tuple(row["refuses"]), "card_mib": float(row["card_mib"]), "saves_ms": {k: float(v) for k, v in row["saves_ms"].items()}}))
    return Switches(file, {k: str(v) for k, v in d["base"].items()}, float(d["memory"]["room_mib"]), tuple(got))


def load(path: Path) -> Switches:
    return parse(json.loads(path.read_text()), path)


def digest(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check(s: Switches, arriving: frozenset[str] = frozenset()) -> list[str]:
    """Everything that would make a launch with all of them refuse its start or show nothing. arriving: libraries that are looked at elsewhere."""
    names = [x.name for x in s.all]
    wrong = [f"{n} stands twice in the list" for n in sorted({n for n in names if names.count(n) > 1})]
    for x in s.all:
        wrong += [f"{x.name} needs {n}, which is not in the list or the base" for n in x.needs if n not in names and n not in s.base]
        wrong += [f"{x.name} refuses {n}, which is on" for n in x.refuses if n in names or s.base.get(n, "0") not in ("0", "")]
        if x.name in s.base:
            wrong.append(f"{x.name} is in the base already ({s.base[x.name]}): one place for each setting")
        for lib, noted in x.libraries.items():
            p = s.file.parent / lib
            if lib in arriving:
                continue
            if not p.is_file():
                wrong.append(f"{x.name}: the library {lib} is not there")
            elif (now := digest(p)) != noted:
                wrong.append(f"{x.name}: the library {lib} is {now[:12]}, delivered as {noted[:12]}")
    if (need := sum(x.card_mib for x in s.all)) > s.room_mib:
        wrong.append(f"together they take {need:g} MiB of a card, {s.room_mib:g} are left: the owner decides what stays out")
    return wrong


def with_needs(s: Switches, some: frozenset[str]) -> frozenset[str]:
    names, todo = set(), list(some)
    known = {x.name for x in s.all}
    while todo:
        n = todo.pop()
        if n in known and n not in names:
            names.add(n)
            todo += s.named(n).needs
    return frozenset(names)


def env(s: Switches, on: frozenset[str], words: str) -> str:
    rows = [f"# {words}, written {utc()} from {s.file.name}: {len(on)} of {len(s.all)} switches on"]
    rows += [f"{k}={v}" for k, v in s.base.items()]
    rows += [f"{x.name}={x.on if x.name in on else x.off}" for x in s.all]
    return "\n".join(rows) + "\n"


def settings(arm: str) -> dict[str, str]:
    return dict(line.split("=", 1) for line in arm.splitlines() if "=" in line and not line.startswith("#"))


def without_cards(command: list[str], more: dict[str, str]) -> tuple[int, str]:
    """How a program ended that ran with these settings and saw no card, and the last thing it said."""
    done = subprocess.run(command, env={**os.environ, **more, "CUDA_VISIBLE_DEVICES": ""}, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    words = [x.strip() for x in done.stdout.splitlines() if x.strip()]
    return done.returncode, words[-1][:240] if words else "(it said nothing)"


OPEN = "import ctypes, os, sys; ctypes.CDLL(sys.argv[1], mode=os.RTLD_NOW)"


def not_opened(words: str, path: str) -> str:
    """The loader's words, and whether they are about the library or about something it leans on, which the engine may have loaded before."""
    lacks = re.search(r"(\S+): cannot open shared object file", words)
    if lacks and lacks[1] != path:
        return f"COULD NOT TELL, {lacks[1]} is not found here (give LD_LIBRARY_PATH as your engine has it)"
    return f"CANNOT BE OPENED: {words}"


def dry(s: Switches, folder: Path, command: list[str]) -> int:
    """What would end a launch before it shows anything, found without a card."""
    arms = sorted(folder.glob("*.env"))
    if not arms or not command:
        print(f"no launch file (*.env) in {folder}: `switches.py arms` writes them" if command else "say after -- how your engine checks its start")
        return 2
    bad = 0
    for library, of in {lib: x.name for x in s.all for lib in x.libraries}.items():
        path = str((s.file.parent / library).resolve())
        code, words = without_cards([sys.executable, "-c", OPEN, path], {})
        if code:
            bad += 1
            print(f"{library} of {of}: {not_opened(words, path)}")
    for arm in arms:
        code, words = without_cards(command, settings(arm.read_text()))
        bad += code != 0
        print(f"PASS     {arm.name}" if code == 0 else f"REFUSED  {arm.name}: {words} (exit {code})")
    names = frozenset(x.name for x in s.all)
    spoiled = next(((x.name, n) for x in s.all for n in x.needs if n in names), None)
    if spoiled is None:
        print("NOT TRIED whether the check can refuse at all: no switch of the list needs another one")
        return 1 if bad else 0
    code, words = without_cards(command, settings(env(s, names - {spoiled[1]}, "spoiled on purpose")))
    if code == 0:
        bad += 1
        print(f"BLIND: it would start {spoiled[0]} without {spoiled[1]}, which {spoiled[0]} needs. Its PASS says nothing: take a check that goes as far as a worker's start")
    else:
        print(f"and it refuses {spoiled[0]} without {spoiled[1]}, as it should: {words}")
    return 1 if bad else 0


def said(s: Switches, arm: str, log: str) -> dict[str, list[str]]:
    """The switches that were on in this launch, by what its log shows of them."""
    set_to = settings(arm)
    out: dict[str, list[str]] = {"ran": [], "named, never at work": [], "silent": []}
    for x in s.all:
        if x.name not in set_to:
            raise ListError(f"{x.name} is not in the launch's settings: they belong to another list")
        if set_to[x.name] == x.on:
            name = re.escape(x.name)
            out["ran" if re.search(rf"\b{name} ran\b", log) else "named, never at work" if re.search(rf"\b{name}\b", log) else "silent"].append(x.name)
    return out


class NextLaunch(Exception):
    def __init__(self, on: frozenset[str]) -> None:
        self.on = on


@dataclass(frozen=True)
class Decided:
    leave_out: tuple[str, ...]
    rest: frozenset[str]    # launched together and passed


def without(s: Switches, some: frozenset[str]) -> frozenset[str]:
    """Everything but these and what needs them."""
    out = set(some)
    while more := {x.name for x in s.all if x.name not in out and out & set(x.needs)}:
        out |= more
    return frozenset(x.name for x in s.all if x.name not in out)


def needs_first(s: Switches, some: tuple[str, ...]) -> tuple[str, ...]:
    """The same in the order of the list, but what is needed stands before what needs it."""
    out: list[str] = []
    for x in some:
        out += [n for n in (*sorted(with_needs(s, frozenset(s.named(x).needs)), key=lambda n: len(with_needs(s, frozenset({n})))), x) if n in some and n not in out]
    return tuple(out)


def halve(s: Switches, suspects: tuple[str, ...], results: list[tuple[frozenset[str], bool]]) -> Decided:
    """What must stay out so that the rest passes together. Raises NextLaunch while a result is missing.
    results: (switches that were on, whether it passed). A part of what passed is taken to pass, and a whole that holds what failed to fail;
    only the last word, that the rest passes, always rests on a launch of its own.
    What has passed stays on while the others are searched: the culprit is the first switch with which the row before it fails, also when it
    fails only together with one of them."""
    def passes(on: frozenset[str], itself: bool = False) -> bool:
        if on in dict(results):
            return dict(results)[on]
        for was, good in results:
            if was >= on and good and not itself or was <= on and not good:
                return good
        raise NextLaunch(on)

    out: list[str] = []
    while not passes(rest := without(s, frozenset(out)), itself=True):
        left, cleared = needs_first(s, tuple(x for x in suspects if x in rest)), ()
        if not left:
            return Decided(tuple(suspects), rest)   # it fails with every suspect out: the suspects are not to blame
        while len(left) > 1:
            half = left[: (len(left) + 1) // 2]
            if passes(without(s, frozenset(suspects) - {*cleared, *half})):
                left, cleared = left[len(half):], cleared + half
            else:
                left = half
        out.append(left[0])
    for x in out[:-1]:   # blamed on the way, perhaps for another's fault
        if passes(back := without(s, frozenset(out) - {x}), itself=True):
            out.remove(x)
            rest = back
    return Decided(tuple(out), rest)


def halving(s: Switches, path: Path, word: str) -> int:
    everything = [x.name for x in s.all]
    if word in ("all", "same", "moves"):
        if path.exists():
            print(f"{path} exists: go on with it, or name another file")
            return 2
        state = {"suspects": [x.name for x in s.all if word in ("all", x.group)], "results": [{"on": everything, "result": "FAIL", "utc": utc()}], "asked": None}
        if not state["suspects"]:
            print(f"no switch is in the group {word}")
            return 2
        print(f"begins with {len(state['suspects'])} suspects. Make sure first that the launch without them passes, or, if its answers are the measure, that a second start "
              "gives them again: else they are not to blame")
    elif not path.exists():
        print("name the suspects first: all, same or moves")
        return 2
    else:
        state = json.loads(path.read_text())
        if word:
            if state["asked"] is None:
                print("it waits for no result")
                return 2
            state["results"].append({"on": state["asked"], "result": word, "utc": utc()})
            state["asked"] = None
    try:
        end = halve(s, tuple(state["suspects"]), [(frozenset(r["on"]), r["result"] == "PASS") for r in state["results"]])
    except NextLaunch as launch:
        n = len(state["results"])
        arm = path.with_name(f"{path.stem}-{n}.env")
        arm.write_text(env(s, launch.on, f"halving, launch {n}"))
        write_whole(path, json.dumps({**state, "asked": sorted(launch.on)}, indent=1) + "\n")
        off = sorted(set(everything) - launch.on)
        print(f"NEXT LAUNCH {n}: {arm}\n  " + (f"off: {', '.join(off)}" if len(off) < len(launch.on) else f"on: {', '.join(sorted(launch.on))}") + f"\nthen: switches.py halve {s.file} {path} PASS   (or FAIL)")
        return 0
    write_whole(path, json.dumps(state, indent=1) + "\n")
    if set(end.leave_out) == set(state["suspects"]):
        print("DECIDED: it fails with every suspect out: they are not to blame. Look at the others, at the base, at the check itself")
        return 1
    gone = sorted(set(everything) - end.rest - set(end.leave_out))
    print(f"DECIDED after {len(state['results']) - 1} launches: leave out {', '.join(end.leave_out)}" + (f" (and {', '.join(gone)}, which need it)" if gone else "") + f". The other {len(end.rest)} passed together.")
    print("Take it out of the list (off, not deleted), send it back to its builder with the launch's words, and go on with the rest.")
    return 0


def table(s: Switches) -> str:
    units = sorted({k for x in s.all for k in x.saves_ms})
    rows = ["| switch | answers | by | MiB a card | " + " | ".join(f"ms a {u} (ESTIMATE)" for u in units) + " | shown in |", "|---" * (5 + len(units)) + "|"]
    rows += [f"| `{x.name}` | {'the same' if x.group == 'same' else 'move'} | {x.by} `{x.commit[:8]}` | {x.card_mib:g} | " + " | ".join(f"{x.saves_ms.get(u, 0):g}" for u in units) + f" | {x.shown} |" for x in s.all]
    return "\n".join(rows)


def example(folder: Path) -> dict:
    (folder / "a.so").write_bytes(b"library")
    row = {"on": "1", "off": "0", "group": "same", "by": "x", "commit": "abcdef12", "needs": [], "refuses": [], "libraries": {}, "card_mib": 1, "shown": "r.md", "saves_ms": {"round": 0.1}}
    rows = [{**row, "name": n} for n in "ABCDEFGH"]
    rows[0]["libraries"] = {"a.so": hashlib.sha256(b"library").hexdigest()}
    rows[2]["group"] = "moves"
    rows[4]["needs"] = ["D"]
    return {"base": {"ENGINE": "1"}, "memory": {"room_mib": 100}, "switches": rows}


def self_test() -> int:
    bad = 0

    def same(name: str, got: object, want: object) -> None:
        nonlocal bad
        bad += got != want
        print(f"{'ok  ' if got == want else 'FAIL'} {name}: {got}" + ("" if got == want else f", want {want}"))

    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        s = parse(example(folder), folder / "switches.json")
        same("a whole list", check(s), [])
        on = frozenset(x.name for x in s.all if x.group == "moves")
        same("the arm of the pair", [x for x in env(s, on, "moves").splitlines()[1:] if not x.endswith("=0")], ["ENGINE=1", "C=1"])
        for change, want in ((lambda r: r[1].update(needs=["Z"]), "B needs Z"), (lambda r: r[1].update(refuses=["A"]), "B refuses A, which is on"), (lambda r: r[1].update(name="A"), "A stands twice"),
                             (lambda r: r[1].update(card_mib=500), "together they take 507 MiB"), (lambda r: r[0].update(libraries={"a.so": "0" * 64}), "A: the library a.so is"), (lambda r: r[0].update(libraries={"b.so": "0"}), "A: the library b.so is not there")):
            e = example(folder)
            change(e["switches"])
            same("a fault is named", any(w.startswith(want) for w in check(parse(e, folder / "switches.json"))), True)
        log = "A ran: 6 rows\nB=1\nC ran: 6 rows\nB_WIDE ran: 9 rows\nthe server ran; nothing of D_OLD\nF was here, G ran away"
        same("what a log shows", said(s, env(s, frozenset("ABCDFG"), "x"), log), {"ran": ["A", "C", "G"], "named, never at work": ["B", "F"], "silent": ["D"]})
        try:
            said(s, "A=1\n", log)
        except ListError as e:
            same("another list's settings", str(e)[:6], "B is n")
        # The start check. This one knows that E needs D, as an engine's own refusal would.
        arms = folder / "arms"
        arms.mkdir()
        for name, some in (("all-on", frozenset("ABCDEFGH")), ("all-on-moves", frozenset("C"))):
            (arms / f"{name}.env").write_text(env(s, some, name))
        asks = "import os, sys; e = os.environ; sys.exit('a card is in sight' if e['CUDA_VISIBLE_DEVICES'] else 'E needs D' if e['E'] > e['D'] else 0)"
        engine = [sys.executable, "-c", asks]
        same("a library that is none is found", dry(s, arms, engine), 1)
        whole = parse({**(e := example(folder)), "switches": [{**r, "libraries": {}} for r in e["switches"]]}, folder / "switches.json")
        same("every launch would start, and the check can refuse", dry(whole, arms, engine), 0)
        same("a check that refuses nothing is called blind", dry(whole, arms, [sys.executable, "-c", ""]), 1)
        (arms / "by-hand.env").write_text(env(s, frozenset("CE"), "written by hand"))
        same("a launch file written by hand without what E needs", dry(whole, arms, engine), 1)
        same("no launch files", dry(whole, folder / "none", engine), 2)
        for words, want in (("OSError: libcublas.so.12: cannot open shared object file: No such file or directory", "COULD NOT TELL, libcublas.so.12"), ("OSError: /x/a.so: undefined symbol: gate_v2", "CANNOT BE OPENED: OSError")):
            same("a library, or what it leans on", not_opened(words, "/x/a.so")[: len(want)], want)
        # Halving against culprits known beforehand. A launch fails when it holds every switch of one of the sets.
        def search(s: Switches, faults: list[set[str]]) -> tuple[Decided | None, int]:
            names, results = tuple(x.name for x in s.all), [(frozenset(x.name for x in s.all), False)]
            while len(results) < 100:
                try:
                    return halve(s, names, results), len(results) - 1
                except NextLaunch as launch:
                    results.append((launch.on, not any(f <= launch.on for f in faults)))
            return None, 100

        for faults, out, most in (([{"F"}], {"F"}, 4), ([{"D"}], {"D"}, 4), ([{"B", "G"}], {"G"}, 4), ([{"B"}, {"G"}], {"B", "G"}, 8)):
            end, n = search(s, faults)
            same(f"faults {[sorted(f) for f in faults]}: {n} launches, at most {most}", end and (set(end.leave_out), n <= most, not any(f <= end.rest for f in faults)), (out, True, True))
        # Of 32 a half each time makes five launches, and one more shows the rest. Wherever they stand in the list, and for two that fail only together too.
        row = {**example(folder)["switches"][1], "needs": []}
        many = [f"S{i:02d}" for i in range(32)]
        long = parse({"base": {}, "memory": {"room_mib": 100}, "switches": [{**row, "name": n} for n in many]}, folder / "long.json")
        for words, sets, most in (("one", [[{a}] for a in many], 6), ("two that fail only together", [[{a, b}] for a, b in itertools.combinations(many, 2)], 6), ("two, each enough alone", [[{a}, {b}] for a, b in itertools.combinations(many, 2)], 12)):
            ends = [(search(long, faults), faults) for faults in sets]
            same(f"32 switches, {words}: at most {most} launches", (max(n for (_, n), _ in ends), all(end and not any(f <= end.rest for f in faults) for (end, _), faults in ends)), (most, True))
        # What is needed stands behind what needs it, and is the culprit.
        turned = parse({"base": {}, "memory": {"room_mib": 100}, "switches": [{**row, "name": n, "needs": ["D"] if n == "A" else []} for n in "ABCDEFGH"]}, folder / "turned.json")
        end, n = search(turned, [{"D"}])
        same("the culprit is what another needs", end and (end.leave_out, "A" in end.rest, n <= 4), (("D",), False, True))
        try:
            halve(s, tuple("ABDEFGH"), [(frozenset("ABCDEFGH"), False)])
        except NextLaunch as launch:
            same("what is not suspect stays on, what is needed comes along", ({"C"} <= launch.on, "E" not in launch.on or "D" in launch.on), (True, True))
        # Nothing to judge is no pass.
        (none := folder / "none.json").write_text(json.dumps({**example(folder), "switches": []}))
        (folder / "switches.json").write_text(json.dumps(example(folder)))
        (folder / "off.env").write_text(env(s, frozenset(), "nothing on"))
        (folder / "server.log").write_text(log)
        for words, argv in (("a list without a switch", ["check", str(none)]), ("and its launches", ["arms", str(none), str(folder / "arms0")]), ("a launch with no switch on", ["said", str(folder / "switches.json"), str(folder / "off.env"), str(folder / "server.log")])):
            same(f"{words} is no pass", main(argv), 3)
        same("and no launch was written", (folder / "arms0").exists(), False)
        # Its memory survives between calls.
        (folder / "switches.json").write_text(json.dumps(example(folder)))
        s, state = load(folder / "switches.json"), folder / "h.json"
        halving(s, state, "same")
        for _ in range(20):
            asked = json.loads(state.read_text())["asked"]
            if asked is None:
                break
            halving(s, state, "FAIL" if "H" in asked else "PASS")
        kept = json.loads(state.read_text())
        same("the last word of the state", halve(s, tuple(kept["suspects"]), [(frozenset(r["on"]), r["result"] == "PASS") for r in kept["results"]]).leave_out, ("H",))
    print("switches self-test:", "PASS" if not bad else f"{bad} FAILED")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        return self_test()
    if len(argv) < {"check": 2, "table": 2, "arms": 3, "halve": 3, "said": 4, "dry": 5}.get(argv[0] if argv else "", 99) or (argv[0] == "dry" and argv[3] != "--"):
        print(__doc__)
        return 2
    try:
        s = load(Path(argv[1]))
    except (ListError, ValueError, KeyError, OSError) as e:
        print(f"NOT USABLE: {e}")
        return 2
    if argv[0] == "table":
        print(table(s))
        return 0
    if argv[0] == "said":
        try:
            got = said(s, Path(argv[2]).read_text(), Path(argv[3]).read_text(errors="replace"))
        except (ListError, OSError) as e:
            print(f"NOT USABLE: {e}")
            return 2
        if not any(got.values()):
            print("INCONCLUSIVE: no switch of the list was on in this launch, so its log can show none at work")
            return 3
        print(f"{sum(map(len, got.values()))} switches were on: " + ", ".join(f"{len(v)} {k}" for k, v in got.items()))
        for kind in ("named, never at work", "silent"):
            if got[kind]:
                print(f"{kind}: {', '.join(got[kind])}")
        if quiet := got["silent"] + got["named, never at work"]:
            print("For these the log cannot show that they do anything: ask their builders for the line, or find out why they are not reached")
        return 1 if quiet else 0
    if argv[0] == "dry":
        return dry(s, Path(argv[2]), argv[4:])
    if argv[0] == "halve":
        if len(argv) > 3 and argv[3] not in ("PASS", "FAIL", "all", "same", "moves"):
            print("a result is PASS or FAIL. A launch that could not decide is made again; it is neither")
            return 2
        return halving(s, Path(argv[2]), argv[3] if len(argv) > 3 else "")
    if not s.all:
        print(f"INCONCLUSIVE: {s.file} names no switch yet: there is nothing to look at and nothing to launch")
        return 3
    wrong = check(s)
    print("\n".join(f"WRONG: {w}" for w in wrong) or f"the list is whole: {len(s.all)} switches ({sum(x.group == 'same' for x in s.all)} same, {sum(x.group == 'moves' for x in s.all)} move the last bit), "
          f"{sum(x.card_mib for x in s.all):g} of {s.room_mib:g} MiB a card")
    if not wrong:
        for unit in sorted({k for x in s.all for k in x.saves_ms}):
            print(f"promised together: {sum(x.saves_ms.get(unit, 0) for x in s.all):.2f} ms a {unit} (ESTIMATE: a sum of gains that were each shown alone; expect less)")
    if argv[0] == "check" or wrong:
        return 1 if wrong else 0
    out = Path(argv[2])
    out.mkdir(parents=True, exist_ok=True)
    every, moves = frozenset(x.name for x in s.all), frozenset(x.name for x in s.all if x.group == "moves")
    for name, on, words in (("base", frozenset(), "what serves today"), ("all-on-moves", with_needs(s, moves), "only what moves the last bit: the measure for all-on"), ("all-on", every, "everything on")):
        (out / f"{name}.env").write_text(env(s, on, words))
        print(f"wrote {out / name}.env")
    print("try them without a card (switches.py dry), launch all-on-moves first, then all-on: their greedy answers must be equal word for word (identity_judge.py)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
