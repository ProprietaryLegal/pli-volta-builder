#!/usr/bin/env python3
"""The skill's pages: does an agent find what they name? Front matter, length of the first page, every file named or linked, nothing that no page leads to."""
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
PAGES = [SKILL / "SKILL.md", *sorted((SKILL / "references").rglob("*.md")), *sorted((SKILL / "templates").glob("*.md"))]
TOOLS = [f for folder in ("scripts", "probes") for f in sorted((SKILL / folder).glob("*.*")) if f.is_file()]
# What a page names that lies in a campaign, a build or a release and not in the skill
THEIRS = re.compile(r"^(~|/|\.\.?/|state/|STATE/|arms/|bench/|broken/|docs/|documents/|lanes/|research/|results/|worktrees/)")


def named(text: str) -> set[str]:
    """Files of this skill that a page names in backticks: references/x.md, scripts/x.py ..., or a bare name.md / name.py / name.sh."""
    words = {w.strip("`.,;:()") for code in re.findall(r"`([^`\n]+)`", text) for w in code.split()}
    return {w for w in words if re.fullmatch(r"[A-Za-z0-9_./-]+\.(md|py|sh|json|conf)", w) and not THEIRS.match(w)}


class Pages(unittest.TestCase):
    def test_the_front_matter(self) -> None:
        text = (SKILL / "SKILL.md").read_text()
        head = re.match(r"---\nname: ([a-z0-9-]+)\ndescription: \"((?:[^\"\\]|\\.)*)\"\n---\n", text)
        self.assertTrue(head, "SKILL.md begins with name and a quoted description, nothing else")
        self.assertEqual(head[1], "pli-volta-builder")
        self.assertLessEqual(len(head[2]), 1024, "the limit of the Agent Skills format")
        self.assertLess(text.count("\n"), 500, "SKILL.md is read whole every time: keep it short, details in references")

    def test_every_link_leads_somewhere(self) -> None:
        for p in PAGES:
            for target in re.findall(r"\]\((?!https?:|#|mailto:|<)([^)#\s]+)", p.read_text()):
                self.assertTrue((p.parent / target).exists(), f"{p.relative_to(SKILL)} links to {target}")

    def test_every_file_it_names_is_there(self) -> None:
        here = {f.name for f in SKILL.rglob("*") if f.is_file()}
        missing = []
        for p in PAGES:
            for w in sorted(named(p.read_text())):
                if "/" in w and w.split("/")[0] in ("references", "scripts", "templates", "tests", "agents", "phases"):
                    if not any((base / w).exists() for base in (SKILL, SKILL / "references")):
                        missing.append(f"{p.relative_to(SKILL)}: {w}")
                elif "/" not in w and w not in here and w not in THEIR_FILES:
                    missing.append(f"{p.relative_to(SKILL)}: {w}")
        for f in TOOLS:
            for w in sorted(set(re.findall(r"(?<![\w/.-])(?:references|scripts|templates|tests|probes)/[\w/-]+(?:\.template)?\.(?:md|py|sh|json|conf|cu)", f.read_text()))):
                if not (SKILL / w).exists():
                    missing.append(f"{f.relative_to(SKILL)}: {w}")
        self.assertEqual(missing, [], "\n".join(missing))
        self.assertEqual(sorted(THEIR_FILES - set().union(*(named(p.read_text()) for p in PAGES))), [], "excused, and no page names it: such a list hides a dead name")

    def test_every_section_it_quotes_is_there(self) -> None:
        plain = lambda text: re.sub(r"[*`]", "", re.sub(r"\s+", " ", text))
        pages = {p.name: plain(p.read_text()) for p in PAGES}
        seen = 0
        for p in PAGES + TOOLS:
            text = re.sub(r"\s+", " ", p.read_text())
            quoted = re.findall(r'`?([\w./-]+\.md)`?[),:]* ?\(?"([A-Z][^"]{3,70})"', text) + [(f, t) for t, f in re.findall(r'"([A-Z][^"]{3,70})" in `?([\w./-]+\.md)`?', text)]
            for file, title in quoted:
                seen += 1
                self.assertTrue(title.rstrip(".,") in pages.get(Path(file).name, ""), f"{p.name} sends the reader to {file}, {title!r}, and it is not there")
        self.assertGreater(seen, 8)

    def test_no_page_ends_what_belongs_to_others(self) -> None:
        """Rule 3: end only what you started. One page said of another build's helper that it "is ended"."""
        for p in PAGES:
            text = re.sub(r"[*`]", "", " ".join(p.read_text().split()))
            said = re.findall(r"(?i)[^.]*\b(?:another|other) (?:build|session|agent|program)s?'s? [^.]*\b(?:is|are|gets|must be) (?:ended|killed|stopped)\b[^.]*\.", text)
            self.assertEqual(said, [], p.name)

    def test_what_goes_out_in_the_owners_name_waits_for_the_owners_word(self) -> None:
        plain = lambda p: re.sub(r"[*`]", "", " ".join(p.read_text().split()))
        gate = re.search(r"3\. Publishing: (.*?) 4\. Spending", plain(SKILL / "SKILL.md"))
        self.assertTrue(gate)
        for what in ("repository", "weights", "post", "pull request", "issue", "comment"):
            self.assertIn(what, gate[1])
        seen = 0
        for p in PAGES:
            for said in re.findall(r"[^.]*\b(?:go|goes|send|sends) (?:back )?(?:upstream|to them)\b[^.]*\.|[^.;]*\bsend wins[^.;]*[.;]", plain(p)):
                seen += 1
                self.assertIn("owner", said, f"{p.name}: {said}")
        self.assertGreater(seen, 2)

    def test_every_tool_prints_its_page_without_arguments(self) -> None:
        for f in sorted((SKILL / "scripts").glob("*.*")):
            if f.name == "chat.py":     # only imported
                continue
            text = f.read_text()
            first = re.search(r'"""(.+)', text)[1] if f.suffix == ".py" else next(line[2:] for line in text.splitlines()[1:] if line.startswith("# "))
            r = subprocess.run([sys.executable if f.suffix == ".py" else "bash", str(f)], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
            self.assertEqual(r.returncode, 2, f"{f.name}: {r.stdout}{r.stderr}")
            self.assertIn(first.strip(), r.stdout, f"{f.name} without arguments does not say what it is")

    def test_nothing_is_an_orphan(self) -> None:
        said = "\n".join(p.read_text() for p in PAGES) + "\n".join(f.read_text() for f in (SKILL / "scripts").glob("*.py"))
        for f in [*(SKILL / "references").rglob("*.md"), *(SKILL / "scripts").glob("*.*"), *(SKILL / "templates").glob("*.*")]:
            if "__pycache__" not in f.parts:
                self.assertIn(f.name, said, "no page leads to it")

    def test_long_pages_have_contents(self) -> None:
        long = [p for p in (SKILL / "references").rglob("*.md") if p.read_text().count("\n") > 150]
        self.assertEqual([p.name for p in long if not re.search(r"(?i)contents", p.read_text()[:1500])], [], "say at the top of a long page what is where")

    def test_the_templates_are_valid(self) -> None:
        for f in (SKILL / "templates").glob("*.json"):
            json.loads(f.read_text())


# Files a build or a campaign has, made from a template or by a tool
THEIR_FILES = set("""BRIEF.md FAULTS.json LLM-README.md README.md REPORT.md SUMMARY.md WORK.json config.json halving.json install.sh launches.sh measure.sh results.json
 upstream.rows.json""".split())

if __name__ == "__main__":
    if sys.argv[1:] == ["--list"]:
        for p in PAGES:
            print(p.relative_to(SKILL), sorted(named(p.read_text())))
        sys.exit()
    unittest.main()
