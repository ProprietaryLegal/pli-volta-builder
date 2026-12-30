#!/usr/bin/env python3
"""fill_page.py places: does every place where a figure is told show the figure that was measured, and none the old one? Files, and pages behind addresses."""
from __future__ import annotations

import contextlib
import http.server
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from collections.abc import Iterator
from functools import partial
from pathlib import Path

TOOL = str(Path(__file__).resolve().parents[1] / "scripts/fill_page.py")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_: object) -> None:
        pass


class Places(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name)
        (self.home / "results.json").write_text(json.dumps({"read_128000_read_per_s": 9189.4, "one_chat": 412.6}))
        (self.home / "README.md").write_text("It reads **9,189\ntokens a second** and\nwrites `413` for one chat.\n")
        (self.home / "site").mkdir()
        (self.home / "site/index.html").write_text("<html><body><p>Reads <b>9,189</b>&nbsp;tokens a&#32;second.</p><style>b{width:8731px}</style></body></html>")

    @contextlib.contextmanager
    def server(self) -> Iterator[str]:
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(self.home / "site"))) as s:
            threading.Thread(target=s.serve_forever, daemon=True).start()
            yield f"http://127.0.0.1:{s.server_address[1]}"
            s.shutdown()

    def do(self, *lines: str, want: int) -> str:
        (self.home / "PLACES").write_text("\n".join(lines) + "\n")
        r = subprocess.run([sys.executable, TOOL, "places", "PLACES", "results.json"], cwd=self.home, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, want, r.stdout + r.stderr)
        return r.stdout

    def test_a_mark_left_open_on_purpose_goes_through_and_is_found_before_the_push(self) -> None:
        def tool(*words: str) -> tuple[int, str]:
            r = subprocess.run([sys.executable, TOOL, *words], cwd=self.home, capture_output=True, text=True, timeout=60)
            return r.returncode, r.stdout + r.stderr

        (self.home / "card.template.md").write_text("Reads {{read_128000_read_per_s:,.0f}}.\nScience: {{TONIGHT: the score, it still runs}}.\n")
        code, said = tool("fill", "card.template.md", "results.json", "--out", "out/card.md")
        self.assertEqual(code, 0, said)
        self.assertIn("line 2", said)
        self.assertEqual((self.home / "out/card.md").read_text(), "Reads 9,189.\nScience: {{TONIGHT: the score, it still runs}}.\n")
        self.assertEqual(tool("check", "out")[0], 1)

    def test_every_place_shows_what_was_measured(self) -> None:
        """Neither where a line ends nor how a word is set counts."""
        with self.server() as at:
            self.do("# where the figures of this release are told", "",
                    "README.md | must hold | {{read_128000_read_per_s:,.0f}} tokens a second", "README.md | must hold | writes {{one_chat:.0f}} for one chat",
                    f"{at}/index.html | must hold | Reads {{{{read_128000_read_per_s:,.0f}}}} tokens a second.", "* | must not hold | 8731", want=0)

    def test_a_place_that_was_forgotten(self) -> None:
        (self.home / "card.md").write_text("It reads 8,731 tokens a second.\n")
        said = self.do("README.md | must hold | {{read_128000_read_per_s:,.0f}} tokens a second", "card.md | must hold | {{read_128000_read_per_s:,.0f}} tokens a second", "* | must not hold | 8,731", want=1)
        self.assertRegex(said, r"(?m)^WRONG +card\.md: \"9,189 tokens a second\" does not stand there$")
        self.assertRegex(said, r"(?m)^WRONG +card\.md: \"8,731\" still stands there$")
        self.assertRegex(said, r"(?m)^ok +README\.md")

    def test_a_figure_inside_a_longer_one_is_another_figure(self) -> None:
        (self.home / "card.md").write_text("It reads 19,189 tokens a second, a turn takes 9,189.5 ms, and the old card gave 18,731.\n")
        said = self.do("card.md | must hold | {{read_128000_read_per_s:,.0f}}", "card.md | must not hold | 8,731", want=1)
        self.assertRegex(said, r'(?m)^WRONG +card\.md: "9,189" does not stand there$')
        self.assertRegex(said, r'(?m)^ok +card\.md: "8,731" is gone$')
        # beside a stop, a bracket, a cell of a table, a word that a tag parted from it
        (self.home / "card.md").write_text("<html><body><p>Fast.</p><p>9,189</p><table><tr><td>4,200</td><td>9,189</td></tr></table>(9,189), then 9,189.</body></html>")
        for before in ("4,200 9,189", "Fast. 9,189", "(9,189)", "9,189."):
            self.do(f"card.md | must hold | {before}", want=0)

    def test_what_could_not_be_read_is_not_right(self) -> None:
        with self.server() as at:
            self.assertRegex(self.do(f"{at}/gone.html | must not hold | 8,731", want=3), r"(?m)^NOT READ +\S+gone\.html: .*404")
        self.assertRegex(self.do("gone.md | must not hold | 8,731", want=3), r"(?m)^NOT READ +gone\.md")

    def test_a_list_that_says_nothing_is_no_yes(self) -> None:
        self.assertIn("INCONCLUSIVE", self.do("# nothing yet", want=3))
        self.assertIn("line 1", self.do("README.md | shows | 9,189", want=2))
        self.assertIn("line 1: no file gives a figure named speed", self.do("README.md | must hold | {{speed}}", want=2))


if __name__ == "__main__":
    unittest.main()
