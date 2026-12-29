#!/usr/bin/env python3
"""boundary_check.py TREE [--deny DENY.txt] [--max-bytes 1048576] : the data-boundary check before a commit or a
publish. One run of this plus one human (or independent) privacy read is the check; then publish.

Flags, per file and line (gpu-id, email, secret and deny in the names of files and folders too):
  size       a file over --max-bytes (weights, captures and logs do not belong in a repository; reference them by
             path and sha256)
  extension  weight, archive, array and capture formats (.safetensors .gguf .bin .pt .pth .npz .npy .pkl .tar .gz
             .tgz .zip .zst .7z .jsonl)
  link       a link with an absolute path, out of the tree or to nothing: the path itself goes out, what it leads to does not
  gpu-id     a GPU UUID (GPU-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx) or MIG UUID
  ip         an IPv4 address other than 127.0.0.1 and 0.0.0.0
  email      an e-mail address, except GitHub noreply addresses and those of example.org, .com and .net (reserved for examples)
  home-path  an absolute home path (/home/<name>/, /Users/<name>/, C:\\Users\\<name>\\)
  secret     common token shapes (ghp_, github_pat_, hf_, sk-, AKIA..., "PRIVATE KEY")
  deny       any regex from DENY.txt (one per line, case-insensitive; # comments): YOUR host names, people's and
             clients' names, private repository names, private paths, session and agent names. KEEP DENY.txt OUT
             OF THE REPOSITORY: it is itself private.
A line that contains the marker "boundary: allow" is skipped (use it sparingly, in documentation of the rule only). A file that is no
text in UTF-8 is a hit: nobody has looked into it.

Exit 0 CLEAN (it says how many files it read), 1 HITS (every hit printed), 2 usage, 3 INCONCLUSIVE: TREE is no folder, there
is nothing to read in it or a folder that cannot be read, or DENY.txt cannot be read or holds no pattern. Never a pass.
The tree is walked whole (hidden folders too, but not .git, which is a file in a worktree).
`--self-test` builds a temporary tree with one planted item per rule and checks each is found.
"""
import argparse
import contextlib
import io
import os
import re
import sys
import tempfile

EXT = {".safetensors", ".gguf", ".bin", ".pt", ".pth", ".npz", ".npy", ".pkl", ".tar", ".gz", ".tgz", ".zip",
       ".zst", ".7z", ".jsonl"}
RULES = [
    ("gpu-id", re.compile(r"\b(GPU|MIG)-[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")),
    ("ip", re.compile(r"\b(?!127\.0\.0\.1\b)(?!0\.0\.0\.0\b)(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}\b")),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@(?!users\.noreply\.github\.com\b|(?:[a-z0-9-]+\.)*example\.(?:com|org|net)\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("home-path", re.compile(r"(/home/[a-z_][\w.-]*/|/Users/[\w.-]+/|C:\\Users\\[\w.-]+\\)")),
    ("secret", re.compile(r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|\bhf_[A-Za-z0-9]{25,}|\bsk-[A-Za-z0-9-]{20,}|AKIA[0-9A-Z]{16}|PRIVATE KEY-----)")),  # boundary: allow (a planted test value)
]
ALLOW = "boundary: allow"


def scan(tree, deny, max_bytes):
    """(hits, how many files with something in them were read, the places that could not be)"""
    hits, seen, unread = [], 0, []
    inside = os.path.join(os.path.realpath(tree), "")
    for root, dirs, files in os.walk(tree, onerror=lambda e: unread.append(f"{e.filename}: {e.strerror}")):
        links = [d for d in dirs if os.path.islink(os.path.join(root, d))]   # os.walk does not go into these
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in [f for f in files if f != ".git"] + links:
            path = os.path.join(root, name)
            rel = os.path.relpath(path, tree)
            # a name has no place for the marker: a version of four numbers or a folder called home is left alone
            hits += [f"{rel}: {rule} (in the path)" for rule, rx in RULES if rule in ("gpu-id", "email", "secret") and rx.search(rel)]
            for rx in deny:
                if rx.search(rel):
                    hits.append(f"{rel}: deny (in the path) {rx.pattern}")
            if os.path.islink(path) and (os.path.isabs(os.readlink(path)) or not os.path.exists(path) or not os.path.realpath(path).startswith(inside)):
                hits.append(f"{rel}: link to {os.readlink(path)}")
                continue
            if name in links:
                continue   # a folder of this tree, looked at where it lies
            try:
                size = os.path.getsize(path)
            except OSError as e:   # a folder that can be listed and not entered
                unread.append(f"{path}: {e.strerror}")
                continue
            if size > max_bytes:
                hits.append(f"{rel}: size {size} bytes")
            if os.path.splitext(name)[1].lower() in EXT:
                hits.append(f"{rel}: extension")
            try:
                with open(path, encoding="utf-8") as f:
                    lines = f.readlines()
            except (UnicodeDecodeError, OSError):
                lines = ["\0"]
            if any("\0" in line for line in lines):   # a text in UTF-16 can pass for UTF-8, with a zero beside each letter: no name is found in it
                hits.append(f"{rel}: not readable as text (binary?)")
                continue
            seen += bool(lines)
            for n, line in enumerate(lines, 1):
                if ALLOW in line:
                    continue
                for rule, rx in RULES:
                    if rx.search(line):
                        hits.append(f"{rel}:{n}: {rule}")
                for rx in deny:
                    if rx.search(line):
                        hits.append(f"{rel}:{n}: deny {rx.pattern}")
    return hits, seen, unread


def load_deny(path):
    with open(path, encoding="utf-8-sig") as f:   # -sig: a list from Windows begins with a mark that would belong to the first name
        lines = [line.strip() for line in f]
    out = []
    for line in lines:
        if line and not line.startswith("#"):
            if "\t" in line:   # a second column would have to stand in the text too: such a pattern finds nothing
                raise ValueError(f"{line!r} holds a tab: one pattern a line and nothing behind it")
            try:
                out.append(re.compile(line, re.I))
            except re.error as e:
                raise ValueError(f"{line!r} is no pattern: {e}") from None
    if not out:
        raise ValueError(f"{path} holds no pattern")
    return out


def self_test():
    planted = {
        "a.md": "the card GPU-1a2b3c4d-1111-2222-3333-444455556666 failed\n",  # boundary: allow (a planted test value)
        "b.md": "reach it on 192.168.1.20 or 127.0.0.1\n",  # boundary: allow (a planted test value)
        "c.md": "write to someone@example.se, not to a@example.org; commits as 1+x@users.noreply.github.com\n",  # boundary: allow (a planted test value)
        "d.md": "the log is in /home/alice/logs\n",  # boundary: allow (a planted test value)
        "e.md": "token ghp_ABCDEFGHIJKLMNOPQRSTUVWX12\n",  # boundary: allow (a planted test value)
        "f.md": "served from host bigbox\n",
        "w.safetensors": "x",
        "ok.md": "nothing private here; version 1.2.3; port 8000\n",
    }
    want = {"a.md:1: gpu-id", "b.md:1: ip", "c.md:1: email", "d.md:1: home-path", "e.md:1: secret",
            "f.md:1: deny bigbox", "w.safetensors: extension"}
    card = "GPU-1a2b3c4d-1111-2222-3333-444455556666.csv"  # boundary: allow (a planted test value)
    want |= {f"{card}: gpu-id (in the path)", "u.txt: not readable as text (binary?)"}
    with tempfile.TemporaryDirectory() as d:
        nobodys = "lib-1.2.3.4/home/parts"   # neither an address nor somebody's home  # boundary: allow (a planted test value)
        os.makedirs(os.path.join(d, nobodys))
        for k, v in {**planted, card: "watts\n", nobodys + "/ok.md": "nothing private here\n"}.items():
            open(os.path.join(d, k), "w").write(v)
        open(os.path.join(d, ".git"), "w").write("gitdir: /home/alice/repo/.git/worktrees/here\n")   # in a worktree a file and no folder; git never takes it  # boundary: allow (a planted test value)
        open(os.path.join(d, "u.txt"), "wb").write("served from bigbox\n".encode("utf-16-le"))
        open(os.path.join(d, "big.txt"), "w").write("x" * 2000)
        for name, to in (("out.md", ".."), ("gone.md", "gone"), ("whole.md", os.path.join(d, "ok.md")), ("fine.md", "ok.md")):
            os.symlink(to, os.path.join(d, name))
            want |= set() if name == "fine.md" else {f"{name}: link to {to}"}
        hits = set(scan(d, [re.compile("bigbox", re.I)], 1000)[0])
        ends = without_a_pass(os.path.join(d, "new"))
    want.add("big.txt: size 2000 bytes")
    missing, extra = want - hits, hits - want
    for h in sorted(want):
        print(("ok   found " if h in hits else "FAIL missed ") + h)
    for h in sorted(extra):
        print("FAIL unexpected " + h)
    for words, good, seen in ends:
        print(("ok   " if good else "FAIL ") + words + ("" if good else f": {seen}"))
    ok = not missing and not extra and all(good for _, good, _ in ends)
    print("boundary_check self-test:", "PASS" if ok else "FAILED")
    return 0 if ok else 1


def without_a_pass(d):
    """[(words, as it should be, what was seen)]: who looks at nothing does not call it clean."""
    os.makedirs(os.path.join(d, "tree/deep"))
    os.makedirs(os.path.join(d, "empty/deep"))
    tree, names = os.path.join(d, "tree"), os.path.join(d, "names")
    open(os.path.join(tree, "deep/ok.md"), "w").write("nothing private here\n")
    open(names, "w").write("# my names\n\n")
    open(names + "3", "w").write("bigbox\tit runs on bigbox\n")
    open(os.path.join(d, "empty/deep/nothing.md"), "w").close()
    asked = [("a clean tree says how many files it read", [tree], 0, "BOUNDARY CLEAN: 1 file read"),
             ("a tree that is not there is not clean", [os.path.join(d, "gone")], 3, "gone: "),
             ("nor is one with nothing to read in it", [os.path.join(d, "empty")], 3, "nothing to read"),
             ("nor a file given as the tree", [os.path.join(tree, "deep/ok.md")], 3, "ok.md: "),
             ("a list without a name has checked no name", [tree, "--deny", names], 3, "holds no pattern"),
             ("nor has a list that is not there", [tree, "--deny", names + "2"], 3, "names2"),
             ("nor one with a second column", [tree, "--deny", names + "3"], 3, "holds a tab")]
    if os.geteuid():   # root may read everything
        os.mkdir(os.path.join(d, "shut"), 0)
        asked.append(("a folder that cannot be read is not clean", [d], 3, "shut: "))
        os.mkdir(half := os.path.join(d, "half"))
        open(os.path.join(half, "a.md"), "w").close()
        os.chmod(half, 0o444)
        asked.append(("nor one that can be listed and not entered", [half], 3, "a.md: "))
    got = []
    for words, argv, code, part in asked:
        with contextlib.redirect_stdout(io.StringIO()) as said:
            end = main(argv)
        got.append((words, end == code and part in said.getvalue(), (end, said.getvalue())))
    if os.geteuid():
        os.chmod(half, 0o700)   # or it could not be removed
    return got


def main(argv):
    if argv == ["--self-test"]:
        return self_test()
    if not argv:
        print(__doc__)
        return 2
    p = argparse.ArgumentParser()
    p.add_argument("tree")
    p.add_argument("--deny")
    p.add_argument("--max-bytes", type=int, default=1048576)
    a = p.parse_args(argv)
    try:
        deny = load_deny(a.deny) if a.deny else []
    except (OSError, ValueError) as e:
        print(f"BOUNDARY INCONCLUSIVE: your private names cannot be checked: {e}")
        return 3
    hits, seen, unread = scan(a.tree, deny, a.max_bytes)
    print("".join(f"{h}\n" for h in hits) + "".join(f"NOT LOOKED AT {u}\n" for u in unread), end="")
    if hits:
        print(f"BOUNDARY HITS: {len(hits)}; fix each before any commit or publish")
        return 1
    if unread or not seen:
        why = f"{len(unread)} place{'s' * (len(unread) != 1)} could not be read" if unread else f"there is nothing to read in {a.tree}"
        print(f"BOUNDARY INCONCLUSIVE: {why}; this is not a pass")
        return 3
    print(f"BOUNDARY CLEAN: {seen} file{'s' * (seen != 1)} read" + ("" if a.deny else " (no deny list given: your private names were NOT checked)"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
