#!/usr/bin/env python3
"""take_delivery.py : a builder's finished switch goes into the one engine that will be launched, whole or not at all.

  take_delivery.py check DELIVERY.json     is it complete, and does it fit what is there? The builder runs this before reporting
  take_delivery.py take  DELIVERY.json     the owner: merges the commit, freezes the libraries, adds the switches to the list
  take_delivery.py --self-test
     --campaign campaign.json              its `engine` part names worktree, libraries, switches and delivered

DELIVERY.json (templates/DELIVERY.json shows one):
  {"builder": "gate", "commit": "1a2b3c4", "words": "the gate's four programs in one launch",
   "libraries": {"fast_gate.so": {"from": "build/fast_gate.so", "sha256": "..."}},      from: seen from this file's folder
   "switches": [{"name": "FAST_GATE", "on": "1", "off": "0", "group": "same", "needs": [], "refuses": [], "libraries": ["fast_gate.so"],
                 "card_mib": 12, "shown": "reports/gate.md", "saves_ms": {"round": 0.12, "turn": 0, "read": 0}}],
   "doubts": "none on the card; the saving in a turn is an estimate"}

Taken in this order, and stopped with nothing changed at the first fault: the delivery is whole; the engine's worktree is clean; every
library is the file the builder tested (sha256); the list with the new switches could be launched (scripts/switches.py check); the
commit merges without a conflict. Then the libraries are put in place, then the list, then one line in the record of deliveries.
A switch that is there already is replaced by the new delivery. A commit merged by hand before is not merged again.
It needs git. Exit: 0 done or fits, 1 refused (nothing changed), 2 usage.
"""
from __future__ import annotations

import fcntl
import json
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # Python leaves it out where PYTHONSAFEPATH is set
from campaign import EngineSettings, SettingsError, git, load as load_campaign, own_git, utc, write_whole
from switches import FIELDS, ListError, Switches, check, digest, parse


class Refused(Exception):
    """Nothing was changed; the text says why."""


@dataclass(frozen=True)
class Delivery:
    builder: str
    commit: str
    words: str
    doubts: str
    libraries: dict[str, tuple[Path, str]]   # name -> where the builder left it, its sha256
    rows: tuple[dict, ...]                   # as in the list, the libraries still by name


def read(file: Path) -> Delivery:
    try:
        d = json.loads(file.read_text())
    except (OSError, ValueError) as e:
        raise Refused(f"cannot read {file}: {e}") from None
    if set(d) - {"about"} != (want := {"builder", "commit", "words", "libraries", "switches", "doubts"}):
        raise Refused(f"a delivery has exactly these fields: {', '.join(sorted(want))}")
    for k in ("builder", "commit", "words", "doubts"):
        if not isinstance(d[k], str) or not d[k].strip():
            raise Refused(f"{k} is empty" + (" (write `none` when there is no doubt left)" if k == "doubts" else ""))
    libraries = {}
    for name, x in d["libraries"].items():
        if Path(name).name != name or set(x) != {"from", "sha256"}:
            raise Refused(f"library {name}: a plain file name with `from` and `sha256` is needed")
        libraries[name] = ((file.parent / x["from"]).resolve(), x["sha256"])
    if not d["switches"]:
        raise Refused("no switch: a change without a switch cannot be taken out again")
    want = FIELDS - {"by", "commit"}
    for row in d["switches"]:
        if set(row) != want:
            raise Refused(f"switch {row.get('name', '?')}: {', '.join(sorted(set(row) ^ want))} is missing or not a field")
        if unknown := set(row["libraries"]) - set(libraries):
            raise Refused(f"switch {row['name']} names {min(unknown)}, which is not among the libraries")
    if idle := set(libraries) - {n for row in d["switches"] for n in row["libraries"]}:
        raise Refused(f"no switch uses {min(idle)}")
    return Delivery(d["builder"], d["commit"], d["words"], d["doubts"], libraries, tuple(d["switches"]))


def fits(e: EngineSettings, d: Delivery) -> tuple[Switches, dict, bool]:
    """The list as it will be, its text, and whether the commit has to be merged. Looks only."""
    if (r := git(e.worktree, "status", "--porcelain", "--untracked-files=no")).returncode or r.stdout.strip():
        raise Refused(f"{e.worktree} is not a clean worktree: {(r.stderr or r.stdout).strip()[:200]}")
    if git(e.worktree, "rev-parse", "--verify", "-q", f"{d.commit}^{{commit}}").returncode:
        raise Refused(f"the commit {d.commit} is not in {e.worktree}")
    for name, (path, noted) in d.libraries.items():
        if not path.is_file():
            raise Refused(f"the library {path} is not there")
        if (now := digest(path)) != noted:
            raise Refused(f"{name} is {now[:12]}, the delivery says {noted[:12]}: not the file that was tested")
    place = {name: os.path.relpath(e.libraries / name, e.switches.parent) for name in d.libraries}
    try:
        text = json.loads(e.switches.read_text())
        mine = {row["name"] for row in d.rows}
        for row in text["switches"]:
            if row["name"] not in mine and (shared := set(row["libraries"]) & set(place.values())):
                raise Refused(f"{row['name']} uses a library of the same name already ({min(shared)}): give yours another name")
        rows = [r for r in text["switches"] if r["name"] not in mine]
        rows += [{**r, "libraries": {place[n]: d.libraries[n][1] for n in r["libraries"]}, "by": d.builder, "commit": d.commit} for r in d.rows]
        text = {**text, "switches": rows}
        new = parse(text, e.switches)
    except (OSError, ValueError, KeyError, ListError) as err:
        raise Refused(f"the list {e.switches}: {err}") from None
    if wrong := check(new, frozenset(place.values())):
        raise Refused("the list could not be launched with it:\n  " + "\n  ".join(wrong))
    return new, text, git(e.worktree, "merge-base", "--is-ancestor", d.commit, "HEAD").returncode != 0


def take(e: EngineSettings, d: Delivery) -> str:
    with open(e.switches.parent / ".take.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        new, text, merge = fits(e, d)
        e.libraries.mkdir(parents=True, exist_ok=True)
        waiting = {}
        for name, (path, noted) in d.libraries.items():
            waiting[name] = e.libraries / f".{name}.new"
            shutil.copy2(path, waiting[name])
            if digest(waiting[name]) != noted:
                raise Refused(f"{name} changed while it was copied")
        if merge and (r := git(e.worktree, "merge", "--no-ff", "-q", "-m", f"merge: {d.words} ({d.builder})", d.commit)).returncode:
            files = git(e.worktree, "diff", "--name-only", "--diff-filter=U").stdout.split()
            git(e.worktree, "merge", "--abort")
            for w in waiting.values():
                w.unlink()
            raise Refused(f"CONFLICT in {', '.join(files) or (r.stderr or r.stdout).strip()[:200]}: the builder brings the branch up to date and delivers again")
        for name, w in waiting.items():
            os.replace(w, e.libraries / name)
        write_whole(e.switches, json.dumps(text, indent=1) + "\n")
        head = git(e.worktree, "rev-parse", "--short=10", "HEAD").stdout.strip()
        fresh = not e.delivered.exists()
        with e.delivered.open("a") as f:
            if fresh:
                f.write("| When | Builder | Commit | Engine | Switches | MiB a card | Promised, ms | What | Doubts |\n|---|---|---|---|---|---|---|---|---|\n")
            promised = "; ".join(f"{k} {sum(r['saves_ms'].get(k, 0) for r in d.rows):g}" for k in sorted({k for r in d.rows for k in r["saves_ms"]}))
            cells = [utc(), d.builder, d.commit, head, ", ".join(f"{r['name']} ({r['group']})" for r in d.rows), f"{sum(r['card_mib'] for r in d.rows):g}", promised, d.words, d.doubts]
            f.write("| " + " | ".join(" ".join(c.split()).replace("|", "/") for c in cells) + " |\n")
        return f"TAKEN: the engine is {head}, {len(new.all)} switches are on\nnext: frozen_test.sh {e.worktree} {head} -- the CPU tests of what it touched; then tell the builder it is in"


def self_test() -> int:
    own_git()
    bad = 0

    def says(name: str, act, want: str) -> None:
        nonlocal bad
        try:
            got = act()
        except (Refused, SettingsError) as e:
            got = f"refused: {e}"
        good = want in got
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} {name}: {' '.join(got.split())[:150]}")

    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        tree = root / "engine"
        tree.mkdir()
        e = EngineSettings(tree, root / "libs", root / "switches.json", root / "DELIVERED.md")

        def sh(*words: str) -> str:
            r = git(tree, *words)
            r.check_returncode()
            return r.stdout.strip()

        def commit(branch: str, start: str, file: str, text: str) -> str:
            sh("checkout", "-q", "-B", branch, start)
            (tree / file).write_text(text)
            sh("add", file)
            sh("commit", "-q", "-m", file)
            return sh("rev-parse", "HEAD")

        sh("init", "-q")
        sh("symbolic-ref", "HEAD", "refs/heads/main")
        (tree / "gate.py").write_text("old\n")
        sh("add", "gate.py")
        sh("commit", "-q", "-m", "first")
        first = sh("rev-parse", "HEAD")
        gate, other = commit("gate", first, "gate.py", "new\n"), commit("other", first, "gate.py", "another\n")
        sh("checkout", "-q", "main")
        e.switches.write_text(json.dumps({"base": {}, "memory": {"room_mib": 20}, "switches": []}))
        (root / "gate.so").write_bytes(b"program")
        row = {"name": "FAST_GATE", "on": "1", "off": "0", "group": "same", "needs": [], "refuses": [], "libraries": ["gate.so"], "card_mib": 12, "shown": "gate.md", "saves_ms": {"round": 0.12}}
        good = {"builder": "gate", "commit": gate, "words": "one launch", "doubts": "none", "switches": [row], "libraries": {"gate.so": {"from": "gate.so", "sha256": digest(root / "gate.so")}}}

        def made(**change) -> Delivery:
            (root / "D.json").write_text(json.dumps({**good, **change}))
            return read(root / "D.json")

        untouched = lambda: (sh("rev-parse", "HEAD") == first and not e.libraries.exists() and json.loads(e.switches.read_text())["switches"] == [])
        says("no word on doubts", lambda: str(made(doubts="")), "write `none`")
        says("another library than the tested one", lambda: take(e, made(libraries={"gate.so": {"from": "gate.so", "sha256": "0" * 64}})), "not the file that was tested")
        says("it needs what is not there", lambda: take(e, made(switches=[{**row, "needs": ["SMALL_COPY"]}])), "needs SMALL_COPY")
        says("too much memory", lambda: take(e, made(switches=[{**row, "card_mib": 30}])), "30 MiB of a card, 20 are left")
        says("nothing was changed so far", lambda: str(untouched()), "True")
        says("taken", lambda: take(e, made()), "1 switches are on")
        says("merged, frozen, listed, written down", lambda: str(((tree / "gate.py").read_text(), digest(e.libraries / "gate.so")[:6], [r["by"] for r in json.loads(e.switches.read_text())["switches"]], "| FAST_GATE (same) | 12 | round 0.12 |" in e.delivered.read_text())),
             str(("new\n", digest(root / "gate.so")[:6], ["gate"], True)))
        head = sh("rev-parse", "HEAD")
        says("a conflict", lambda: take(e, made(commit=other, builder="other", libraries={}, switches=[{**row, "name": "OTHER", "card_mib": 0, "libraries": []}])), "CONFLICT in gate.py")
        says("after a conflict all is as before", lambda: str((sh("rev-parse", "HEAD") == head, sh("status", "--porcelain"), len(json.loads(e.switches.read_text())["switches"]))), "(True, '', 1)")
        (root / "gate.so").write_bytes(b"better program")
        says("a better library for the same switch, merged by hand before", lambda: take(e, made(libraries={"gate.so": {"from": "gate.so", "sha256": digest(root / "gate.so")}})), "1 switches are on")
        says("a library name that is taken", lambda: take(e, made(builder="x", libraries={"gate.so": {"from": "gate.so", "sha256": digest(root / "gate.so")}}, switches=[{**row, "name": "SECOND", "card_mib": 1}])), "give yours another name")
        (tree / "gate.py").write_text("half an edit\n")
        says("somebody edits the engine by hand", lambda: take(e, made()), "not a clean worktree")
        path, os.environ["PATH"] = os.environ["PATH"], ""
        says("no git", lambda: take(e, made()), "needs git")
        os.environ["PATH"] = path
    print("take_delivery self-test:", "PASS" if not bad else f"{bad} FAILED")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        return self_test()
    where = None
    if "--campaign" in argv[:-1]:
        i = argv.index("--campaign")
        where = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 2 or argv[0] not in ("check", "take"):
        print(__doc__)
        return 2
    try:
        c = load_campaign(where)
        if c.engine is None:
            raise Refused(f"{c.file} has no `engine` part")
        d = read(Path(argv[1]).resolve())
        if argv[0] == "take":
            print(take(c.engine, d))
        else:
            new, _, merge = fits(c.engine, d)
            print(f"FITS: {len(new.all)} switches with it" + ("" if merge else "; its commit is in the engine already") + ". Whether it merges without a conflict shows when it is taken")
        return 0
    except (Refused, SettingsError) as e:
        print(f"REFUSED, nothing changed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
