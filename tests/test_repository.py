#!/usr/bin/env python3
"""The pages around the skill: links, the versions that must agree, and that every eval case is whole."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/pli-volta-builder"


class Repository(unittest.TestCase):
    def test_links(self) -> None:
        for p in [*ROOT.glob("*.md"), *(ROOT / "evals").glob("*.md")]:
            text = p.read_text()
            anchors = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", text, re.M)}
            for target in re.findall(r"\]\((?!https?:|mailto:)([^)\s]+)", text):
                file, _, anchor = target.partition("#")
                self.assertTrue((p.parent / file).exists(), f"{p.name} links to {target}")
                if anchor and not file:
                    self.assertIn(anchor, anchors, f"{p.name} links to {target}")

    def test_the_readme_names_what_is_there(self) -> None:
        text = (ROOT / "README.md").read_text()
        for f in (SKILL / "scripts").glob("*.*"):
            if f.name != "chat.py":   # imported, no tool itself
                self.assertTrue(f"`{f.name}`" in text, f"the README does not name {f.name}")
        for f in (SKILL / "references").glob("*.md"):
            self.assertTrue(f.name in text, f"the README does not name {f.name}")
        for w in re.findall(r"`((?:references|scripts|templates|tests|agents)/[\w./-]+)`", text):
            self.assertTrue((SKILL / w).exists(), w)

    def test_the_commands_in_the_pages_are_the_tools_own(self) -> None:
        source = {f.name: f.read_text() for f in (SKILL / "scripts").glob("*.*") if f.is_file()}
        named = {n: set(re.findall(rf"{re.escape(n)} ([a-z][\w-]*)", t)) | set(re.findall(r'add_parser\("([\w-]+)"', t)) for n, t in source.items()}
        seen = 0
        for p in [*ROOT.glob("*.md"), *SKILL.rglob("*.md"), *(f for f in (SKILL / "templates").rglob("*") if f.is_file()), ROOT / "evals/README.md"]:
            text = p.read_text()
            if p.name == "CHANGELOG.md":        # what an older version could do is history, and stays
                text = "## ".join(text.split("\n## ")[:2])
            for code in re.findall(r"```.*?```", text, re.S) + re.findall(r"`[^`\n]+`", text):
                for n, rest in re.findall(r"(\w+\.(?:py|sh))\b((?: [^\n`|;&]*)?)", code):
                    if n not in source:
                        continue
                    seen += 1
                    words = rest.split("#")[0].split(" -- ")[0].split()
                    if named[n] and words and re.fullmatch(r"[a-z][a-z-]*", words[0]):
                        self.assertTrue(words[0] in named[n] or f'"{words[0]}"' in source[n], f"{p.name}: {n} {words[0]}")
                    for flag in re.findall(r"(?<![\w-])--[a-z][\w-]*", " ".join(words)):
                        self.assertTrue(flag in source[n], f"{p.name}: {n} {flag}")
        self.assertGreater(seen, 200)

    def test_the_version_is_in_the_changelog(self) -> None:
        version = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]
        self.assertRegex((ROOT / "CHANGELOG.md").read_text(), rf"(?m)^## {re.escape(version)} \(\d{{4}}-\d\d-\d\d\)$")
        self.assertEqual(json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())["plugins"][0]["name"], "pli-volta-builder")

    def test_every_eval_case_is_whole(self) -> None:
        cases = [d for d in (ROOT / "evals").iterdir() if d.is_dir()]
        self.assertGreater(len(cases), 9)
        for d in cases:
            with self.subTest(d.name):
                self.assertRegex((d / "prompt.md").read_text(), r"\A---\n(?:.+\n)+---\n\n\S")
                self.assertIn(f"name: {d.name}\n", (d / "case.yaml").read_text())
                graders = sorted((d / "graders").glob("*.md"))
                self.assertGreater(len(graders), 5)
                self.assertEqual([g.name[:2] for g in graders], [f"{i:02d}" for i in range(1, len(graders) + 1)])
                for w in re.findall(r"Input files: (.+)", (d / "prompt.md").read_text()):
                    for f in w.split(", "):
                        self.assertTrue((d / "files" / f).is_file(), f"{d.name}: {f}")
                self.assertEqual((d / "files").is_dir(), (d / "place-files.sh").is_file())
        for e in json.loads((ROOT / "evals/evals.json").read_text())["evals"]:
            self.assertTrue(e["prompt"].strip())


if __name__ == "__main__":
    unittest.main()
