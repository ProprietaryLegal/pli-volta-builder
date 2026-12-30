#!/usr/bin/env python3
"""fill_page.py : one bench fills every page. No figure is typed twice, and no page goes out with a hole in it.

  fill_page.py fill  PAGE.template.md RESULTS.json [MORE.json ...] --out PAGE.md
      Replaces the marks {{name}} or {{name:FORMAT}} by the figures of the JSON files (bench.py writes results.json; one of your own
      holds what no bench knows: date, commit, sizes, licence). FORMAT is Python's: {{read_128000_read_per_s:,.0f}} gives 9,189.
      If a name is unknown nothing is written and every such mark is told with its line. {{TONIGHT: what is missing}} is a mark left
      open on purpose: it stays as it is, and is told.
  fill_page.py places LIST RESULTS.json [MORE.json ...]
      After a release: does every place show the new figure, and none the old one? LIST has a line for each, committed with the pages:
        README.md | must hold | reads {{read_128000_read_per_s:,.0f}} tokens a second
        https://huggingface.co/OWNER/NAME/raw/main/README.md | must hold | {{read_128000_read_per_s:,.0f}}
        * | must not hold | 8,731                     (* is every place of the list)
      Ends of lines, bold type and the tags of a web page do not count, and 9,189 does not stand in 19,189. A figure in a picture nobody can check here:
      list it in a line that begins with #.
  fill_page.py check FILE_OR_FOLDER ...
      Is a mark still open anywhere, on purpose or not? Run it before every push. Templates may have them and are left out. Where there is no page to look at, it says so and ends with 3.
  fill_page.py --self-test

A figure that changes means: measure, run `fill` for every page again, commit the pages together. Nobody corrects a figure by hand.
Exit: 0 done, 1 open or unknown marks, or a place that is wrong, 2 usage, 3 INCONCLUSIVE: nothing to look at in one of the places, or it could not be read.
"""
from __future__ import annotations

import html
import json
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

MARK = re.compile(r"\{\{([^{}\n]+)\}\}")
LATER = "TONIGHT"   # a mark of this name is left open on purpose
TEXT = {".md", ".txt", ".html", ".json", ".yaml", ".yml", ".sh", ".py", ".toml", ".cfg", ""}


def fill(text: str, known: dict[str, object]) -> tuple[str, list[str]]:
    wrong = []

    def one(m: re.Match[str]) -> str:
        name, _, how = m[1].partition(":")
        line = text.count("\n", 0, m.start()) + 1
        if name.strip() == LATER:
            return m[0]
        if name.strip() not in known:
            wrong.append(f"line {line}: no file gives a figure named {name.strip()}")
            return m[0]
        try:
            return format(known[name.strip()], how)
        except (ValueError, TypeError) as e:
            wrong.append(f"line {line}: {m[0]}: {e}")
            return m[0]

    return MARK.sub(one, text), wrong


def pages(place: Path) -> list[Path]:
    """What goes out from there and can hold a mark: files of text, and no template."""
    files = sorted(x for x in place.rglob("*") if x.is_file() and ".git" not in x.parts) if place.is_dir() else [place] if place.is_file() else []
    return [f for f in files if f.suffix in TEXT and ".template" not in f.name]


def open_marks(files: list[Path]) -> list[str]:
    return [f"{f}:{i}: {m[0]}" for f in files for i, line in enumerate(f.read_text(errors="replace").splitlines(), 1) for m in MARK.finditer(line)]


def check(places: list[str]) -> tuple[int, str]:
    files = {p: pages(Path(p)) for p in places}
    if found := open_marks([f for some in files.values() for f in some]):
        return 1, "\n".join(found)
    if nothing := [p for p, some in files.items() if not some]:
        return 3, f"INCONCLUSIVE: no page to look at in {', '.join(nothing)}. Pages end with {' '.join(sorted(TEXT - {''}))}, or have no ending"
    return 0, f"no open mark in {(n := sum(map(len, files.values())))} file{'s' * (n != 1)}"


def plain(text: str) -> str:
    """The words alone, as a reader sees them: what stands in another cell, paragraph or line is another word."""
    if re.search(r"<(html|body|!doctype)", text, re.IGNORECASE):
        text = re.sub(r"(?i)</?(?:p|div|br|hr|pre|h[1-6]|[uod]l|li|d[td]|table|t[rdh]|section)\b[^>]*>", " ", re.sub(r"(?is)<(script|style)\b.*?</\1>", "", text))
        text = html.unescape(re.sub(r"<[^>]+>", "", text))
    return " ".join(text.replace("*", "").replace("`", "").split())


def read(place: str) -> str:
    if not re.match(r"https?://", place):
        return Path(place).read_text(errors="replace")
    ask = urllib.request.Request(place, headers={"User-Agent": "fill_page", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(ask, timeout=30) as r:
        return r.read().decode(errors="replace")


def stands(words: str, page: str) -> bool:
    """A figure counts whole: 9,189 stands neither in 19,189 nor in 9,189.5."""
    before, after = r"(?<!\d)(?<!\d[.,])" * words[:1].isdigit(), r"(?![.,]?\d)" * words[-1:].isdigit()
    return re.search(before + re.escape(words) + after, page) is not None


def places(rows: str, known: dict[str, object]) -> tuple[int, str]:
    asked: list[tuple[str, bool, str]] = []
    for i, line in enumerate(rows.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|", 2)]
        if len(parts) != 3 or parts[1] not in ("must hold", "must not hold") or not parts[2]:
            return 2, f"line {i}: PLACE | must hold | WORDS, or PLACE | must not hold | WORDS"
        words, wrong = fill(parts[2], known)
        if wrong:
            return 2, f"line {i}: {wrong[0].partition(': ')[2]}"
        asked.append((parts[0], parts[1] == "must hold", plain(words)))
    named = list(dict.fromkeys(p for p, _, _ in asked if p != "*"))
    if not named:
        return 3, "INCONCLUSIVE: the list names no place"
    pages, said, codes = {}, [], {0}
    for p in named:
        try:
            pages[p] = plain(read(p))
        except (OSError, ValueError) as e:         # a page that is not there, no network, an address that is none
            said.append(f"NOT READ {p}: {e}")
            codes.add(3)
    for where, must, words in asked:
        for p in (named if where == "*" else [where]):
            if p in pages:
                right = stands(words, pages[p]) == must
                said.append(f"{'ok      ' if right else 'WRONG   '} {p}: \"{words}\" {'stands there' if right and must else 'is gone' if right else 'does not stand there' if must else 'still stands there'}")
                codes.add(0 if right else 1)
    return 1 if 1 in codes else max(codes), "\n".join(said)


def self_test() -> int:
    text, wrong = fill("Reads {{read:,.0f}} tokens a second.\nMade on {{date}}, {{speed:.1f}} ms, {{gone}}.\n", {"read": 9189.4, "date": "2026-01-02", "speed": "fast"})
    cases = [("a figure in its format", "9,189 tokens" in text, True), ("a word", "2026-01-02" in text, True),
             ("what is wrong is told with its line", wrong, ["line 2: {{speed:.1f}}: Unknown format code 'f' for object of type 'str'", "line 2: no file gives a figure named gone"])]
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "a.md").write_text("fine\n{{TONIGHT: the scores}}\n")
        (Path(folder) / "a.template.md").write_text("{{read}}\n")
        (Path(folder) / "b.md").write_text("fine\n")
        (Path(folder) / "c.pdf").write_text("{{read}}\n")
        at = lambda *names: check([f"{folder}/{n}" for n in names])
        cases += [("an open mark is found, a template may have them", (at("")[0], at("")[1].split("/")[-1]), (1, "a.md:2: {{TONIGHT: the scores}}")),
                  ("a page without one", at("b.md"), (0, "no open mark in 1 file")),
                  *((f"nothing to look at, {words}", (at("b.md", name)[0], at("b.md", name)[1].startswith(f"INCONCLUSIVE: no page to look at in {folder}/{name}.")), (3, True))
                    for words, name in (("a name that is not there", "README.md"), ("a template alone", "a.template.md"), ("a file it does not read", "c.pdf")))]
    bad = 0
    for name, got, want in cases:
        bad += got != want
        print(f"{'ok  ' if got == want else 'FAIL'} {name}: {got}")
    print("fill_page self-test:", "PASS" if not bad else f"{bad} FAILED")
    return 1 if bad else 0


class Twice(Exception):
    """A figure that two files give."""


def figures(files: list[str]) -> dict[str, object]:
    known: dict[str, object] = {}
    for p in files:
        more = json.loads(Path(p).read_text())
        if twice := set(more) & set(known):
            raise Twice(f"{min(twice)} stands in two files: which one is right?")
        known |= more
    return known


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        return self_test()
    writes, looks = len(argv) >= 5 and argv[0] == "fill" and argv[-2] == "--out", len(argv) >= 3 and argv[0] == "places"
    try:
        known = figures(argv[2:-2] if writes else argv[2:] if looks else [])
    except Twice as e:
        print(e)
        return 1
    if looks:
        code, said = places(Path(argv[1]).read_text(), known)
        print(said)
        return code
    if writes:
        text, wrong = fill(Path(argv[1]).read_text(), known)
        if wrong:
            print("NOT WRITTEN:\n" + "\n".join(wrong))
            return 1
        out = Path(argv[-1])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text)
        print(argv[-1])
        for i, line in enumerate(text.splitlines(), 1):
            for m in MARK.finditer(line):
                print(f"still open, line {i}: {m[0]}")
        return 0
    if len(argv) >= 2 and argv[0] == "check":
        code, words = check(argv[1:])
        print(words)
        return code
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
