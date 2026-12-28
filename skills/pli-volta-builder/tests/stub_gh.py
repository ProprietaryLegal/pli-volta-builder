#!/usr/bin/env python3
"""A stand-in for `gh`: it plays recorded answers of GitHub (the variable RECORDED_GITHUB names the file) and sends nothing anywhere.

It knows the two ways scripts/upstream.py asks: `gh api graphql -f query=... -f owner=... -f name=... [-f after=...]` and `gh api repos/...`.
As the real one does it makes a number of digits that are given with -F, and then GitHub refuses the question.
What was not recorded it does not know: it says what GitHub says of something that is not there, and ends with 1. `put` sets it up for a test.
With MEET_AT=FOLDER it answers only once two repositories are being asked about at the same time."""
from __future__ import annotations

import json
import os
import re
import shlex
import sys
import time
from pathlib import Path

RECORDED = Path(__file__).with_name("recorded_github.json")
ASKED = r"(?:pullRequests|issues)\([^)]*states:OPEN|pullRequests|pullRequest\(number:\d+|history|refs|issues|licenseInfo"


def key(words: list[str]) -> str:
    """The name of a question in the recording: the repository, what is asked of it, and from where on."""
    if words[:2] != ["api", "graphql"]:
        return words[1]
    given = dict(w.split("=", 1) for w in words[2:] if "=" in w)
    what = re.search(ASKED, given["query"])[0]
    what = f"open {what.split('(')[0]}" if "states" in what else what.replace("(number:", " ")
    return " ".join([f"{given['owner']}/{given['name']}", what, *([given["after"]] if "after" in given else [])])


def put(folder: Path, recorded: Path = RECORDED) -> dict[str, str]:
    """`gh` in FOLDER, and what a tool's environment needs so that it finds this one first."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "gh").write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(Path(__file__).resolve()))} \"$@\"\n")
    (folder / "gh").chmod(0o755)
    return {"PATH": f"{folder}{os.pathsep}{os.environ['PATH']}", "RECORDED_GITHUB": str(recorded)}


if __name__ == "__main__":
    for flag, word in zip(sys.argv, sys.argv[1:]):
        if flag == "-F" and re.fullmatch(r"\w+=(\d+|true|false|null)", word):
            sys.exit(f"gh: Variable ${word.split('=')[0]} of type String! was provided invalid value")
    if folder := os.environ.get("MEET_AT"):
        (Path(folder) / "_".join(re.sub(r"^repos/", "", key(sys.argv[1:])).split(" ")[0].split("/")[:2])).touch()
        end = time.monotonic() + 10
        while len(os.listdir(folder)) < 2:
            if time.monotonic() > end:
                sys.exit("gh: nobody asked about another repository meanwhile")
            time.sleep(0.01)
    answer = json.loads(Path(os.environ["RECORDED_GITHUB"]).read_text())["answers"].get(key(sys.argv[1:]), {"error": "gh: Not Found (HTTP 404)"})
    if "error" in answer:
        sys.exit(answer["error"])
    print(json.dumps(answer))
