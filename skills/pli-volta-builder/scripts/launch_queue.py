#!/usr/bin/env python3
"""launch_queue.py LIST [--stay] : runs whole launches one after another, unattended, and says loudly what it left out.

LIST is a text file, one launch a line:

    NAME | NEEDS | COMMAND
    all-on-moves | -            | python3 cards.py run --cards all --seconds 1500 --tag moves  -- bash launch.sh arms/all-on-moves.env
    all-on       | all-on-moves | python3 cards.py run --cards all --seconds 1500 --tag all-on -- bash launch.sh arms/all-on.env
    store        | all-on       | python3 cards.py run --cards all --seconds 1500 --tag store  -- bash store_checks.sh

NEEDS names the lines that must have ended with 0 before (with commas; - for none). When one did not, the line is SKIPPED and says why:
a launch whose ground is gone shows nothing and costs the cards. The file may grow while the queue runs; a line already in the log
is not run again, so the same command goes on after an interruption. Lines with # are comments. Start it in a terminal that stays (tmux new -d):
an agent's tool whose time is over would end the launch under way.

To HOLD it, to put another frozen copy in place, say: write a line `end` below the launch that runs. The queue ends when that launch
has ended. Take the line out and give the same command again. A stop signal to the queue does not hold it: the launch it began goes
on, and a terminal multiplexer may wake the stopped queue at once.

Beside LIST it writes LIST.log (one line for each beginning and end) and LIST.out/NAME (the launch's words).
--stay: wait for more lines until one says `end`; without it the queue ends at such a line or when nothing is left.
Exit: 0 every line ended with 0; 1 one did not, or was skipped; 2 a line cannot be read (nothing more is run); 3 the list names no launch.
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # Python leaves it out where PYTHONSAFEPATH is set
from campaign import utc


def read(line: str, number: int, earlier: set[str]) -> tuple[str, list[str], str]:
    parts = [x.strip() for x in line.split("|", 2)]
    if len(parts) != 3 or not re.fullmatch(r"[A-Za-z0-9._-]+", parts[0]) or not parts[2]:
        raise ValueError(f"line {number} is not NAME | NEEDS | COMMAND: {line.strip()[:80]}")
    needs = [] if parts[1] == "-" else [x.strip() for x in parts[1].split(",")]
    if unknown := [x for x in needs if x not in earlier]:
        raise ValueError(f"line {number} needs {unknown[0]}, which no line above it names")
    if parts[0] in earlier:
        raise ValueError(f"line {number}: the name {parts[0]} is used above")
    return parts[0], needs, parts[2]


def results(log: Path) -> dict[str, str]:
    return dict(re.findall(r"^\S+ (\S+) ended (.+)$", log.read_text(), re.M)) if log.exists() else {}


def queue(path: Path, stay: bool, pause: float = 2.0) -> int:
    log, out = Path(f"{path}.log"), Path(f"{path}.out")
    out.mkdir(exist_ok=True)

    def say(words: str) -> None:
        print(f"{utc()} {words}", flush=True)
        with log.open("a") as f:
            f.write(f"{utc()} {words}\n")

    number, names = 0, set()
    while True:
        lines = path.read_text().splitlines()
        if number >= len(lines) or (number == len(lines) - 1 and not path.read_text().endswith("\n") and stay):
            if not stay:
                break
            time.sleep(pause)
            continue
        line, number = lines[number], number + 1
        if line.strip() == "end":
            break
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        name, needs, command = read(line, number, names)
        names.add(name)
        had = results(log)
        if name in had:
            continue
        if missing := [f"{x} ({had.get(x, 'did not run')})" for x in needs if had.get(x) != "0"]:
            say(f"{name} ended SKIPPED, not passed before it: {', '.join(missing)}")
            continue
        say(f"{name} begins: {command}")
        with (out / name).open("ab") as f:
            code = subprocess.run(["bash", "-c", command], stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL).returncode
        say(f"{name} ended {code}")
    if not names:
        print("QUEUE INCONCLUSIVE: the list names no launch, nothing ran")
        return 3
    bad = [f"{n}: {r}" for n, r in results(log).items() if n in names and r != "0"]
    print("QUEUE DONE" + (", but not with 0: " + "; ".join(bad) if bad else ", every line ended with 0"))
    return 1 if bad else 0


def self_test() -> int:
    bad = 0

    def same(name: str, got: object, want: object) -> None:
        nonlocal bad
        bad += got != want
        print(f"{'ok  ' if got == want else 'FAIL'} {name}: {got}" + ("" if got == want else f", want {want}"))

    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "launches"
        path.write_text(f"# a comment\na | - | echo one >> {d}/ran\nb | a | exit 3\nc | b | echo three >> {d}/ran\nd | a | echo four >> {d}/ran\n")
        same("a skipped and a failed line make 1", queue(path, False), 1)
        same("what ran", Path(d, "ran").read_text().split(), ["one", "four"])
        same("how each ended", results(Path(f"{path}.log")), {"a": "0", "b": "3", "c": "SKIPPED, not passed before it: b (3)", "d": "0"})
        with path.open("a") as f:
            f.write(f"e | a,d | echo five >> {d}/ran\n")
        queue(path, False)
        same("the same command again runs only what is new", Path(d, "ran").read_text().split(), ["one", "four", "five"])
        held = path.read_text() + f"end\nf | e | echo six >> {d}/ran\n"
        path.write_text(held)
        queue(path, True)
        same("a line `end` holds what stands below it", Path(d, "ran").read_text().split(), ["one", "four", "five"])
        path.write_text(held.replace("end\n", ""))
        queue(path, False)
        same("and without it the same command goes on there", Path(d, "ran").read_text().split(), ["one", "four", "five", "six"])
        (none := Path(d) / "none").write_text("# nothing yet\n")
        same("a list without a launch is no list that ended well", queue(none, False), 3)
        for text, want in (("x | y | true\n", "line 1 needs y"), ("x | - \n", "line 1 is not NAME"), ("x | - | true\nx | - | true\n", "line 2: the name x")):
            other = Path(d) / "other"
            Path(f"{other}.log").unlink(missing_ok=True)
            other.write_text(text)
            try:
                queue(other, False)
                same("a line that cannot be read", "ran", want)
            except ValueError as e:
                same("a line that cannot be read", str(e)[: len(want)], want)
    print("launch_queue self-test:", "PASS" if not bad else f"{bad} FAILED")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        return self_test()
    paths = [a for a in argv if a != "--stay"]
    if len(paths) != 1 or paths[0].startswith("-") or not Path(paths[0]).is_file():
        print(__doc__)
        return 2
    try:
        return queue(Path(paths[0]), "--stay" in argv)
    except ValueError as e:
        print(f"STOPPED: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
