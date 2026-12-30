#!/usr/bin/env python3
"""upstream.py : what others have for this model on these cards, swept, written down and judged before anything of our own is built.

  upstream.py sweep                  reads every repository on the list for what is new since the last reading, and prints what is not judged
  upstream.py judge ID[,ID...] WORD "why" [--at COMMIT]
                                     in     taken in, measured here and improved (what that gave)   have   ours does the same already (which switch)
                                     no     does not fit this build (a reason to check)             later  fits and is not in yet (what it waits for)
                                     --at   the commit that was taken, when it is not the one the row stands at now
                                     ID may end in a star: one reason for all open rows whose name begins so, and with --in FOLDER only for those whose
                                     files lie there: judge 'owner/engine#*' no "tests of their own server" --in tests/
  upstream.py check [--about WORDS] [--hours N]
                                     may a builder start? Only when each repository was read within N hours (2) and every row is judged; with --about
                                     (attention,gemm) every row that has one of these words in its name, its title or the folder of its files. It names
                                     the words that no row has: then nobody has worked on it, or they call it otherwise
  upstream.py table                  all of it as a page, and what is not ours, by where its files lie
     --list upstream.json            the list (templates/upstream.json explains it); what was read and judged lies beside it in upstream.rows.json

The list names this model's words (`glimmer`, `dflash`) and, for each repository, the paths of the code that this build runs too.
A row is a pull request, a branch or a commit without a pull request that names the model or touches such a path, or an issue that names the
model and holds a figure (a speed, a time, a percentage). **A row is judged at the commit it stands at: when its head moves it is open again.**
Read are the pull requests and the issues of every state (on the first reading all open ones, however old), and the main branch and the branches
as far as they are younger than `since`; and the branches of whoever has a pull request for this model, because what they have not proposed yet
lies there. An engine that you only learn from and do not run gets an empty list of paths; "every path" of a large one is thousands of rows.

It needs `gh` with a login (https://cli.github.com) and only reads. ID: the number of a pull request or an issue, or the whole name from the
table. Exit: 0 done, or a builder may start; 1 something is missing, and what; 2 usage; 3 something could not be read: that is not "nothing new".
"""
from __future__ import annotations

import fcntl
import json
import re
import subprocess
import sys
import threading
from collections import Counter
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # Python leaves it out where PYTHONSAFEPATH is set
from campaign import utc, write_whole

VERDICTS = ("in", "have", "no", "later")
FIGURE = re.compile(r"(?<![a-z_])(?:tok(?:en)?s?\s*(?:/|per\b|a\b)\s*s(?:ec(?:ond)?)?|t/s|tps|ms|ttft)\b|\d\s*%", re.I)   # in a table the unit stands in the head, far from its numbers
REQUEST = "number title state updatedAt mergedAt headRefOid headRefName author{login}headRepository{nameWithOwner}files(first:100){totalCount nodes{path}}"
NEWEST_FIRST = "orderBy:{field:UPDATED_AT,direction:DESC}"
AT_ONCE = 8   # repositories read side by side; GitHub refuses a hundred questions at a time, and each of these asks one


class ListError(Exception):
    """The list, or what lies beside it, cannot be used; the text says why."""


class NotRead(Exception):
    """GitHub did not give an answer; the text says which and why."""


@dataclass(frozen=True)
class Watch:
    file: Path
    since: str                                # the moment of the engine commit this build stands on
    words: tuple[str, ...]
    repositories: dict[str, tuple[str, ...]]  # owner/name -> the paths this build runs too; "" is everything

    def touches(self, repo: str, texts: list[str], files: list[str]) -> str:
        if any(w in t.lower() for w in self.words for t in texts + files):
            return "model"
        return "shared" if any(f.startswith(p) for p in self.repositories[repo] for f in files) else ""


@dataclass(frozen=True)
class Reading:
    at: str = ""        # when the last whole reading began; "" there was none
    to: str = ""        # where the main branch stood
    licence: str = ""
    newest: str = ""    # the newest change of a pull request seen: the next reading goes down to it
    failed: str = ""    # why the last try did not end; "" it did


@dataclass(frozen=True)
class Verdict:
    word: str
    why: str
    head: str
    at: str


@dataclass(frozen=True)
class Row:
    repo: str           # where it was found
    kind: str           # request, branch, commit, issue
    head: str           # the commit it stands at; of an issue the moment of its last change
    title: str
    by: str
    state: str
    day: str
    touches: str        # model, shared, unseen (GitHub does not show all its files); "" not ours, no verdict needed
    place: str          # where most of its files lie
    fork: str = ""      # of a request: the repository that holds its branch
    verdict: Verdict | None = None

    @property
    def open(self) -> bool:
        return bool(self.touches) and (self.verdict is None or not self.head.startswith(self.verdict.head))


@dataclass
class Book:
    file: Path
    readings: dict[str, Reading] = field(default_factory=dict)
    rows: dict[str, Row] = field(default_factory=dict)

    def put(self, name: str, row: Row) -> None:
        old = self.rows.get(name)
        self.rows[name] = replace(row, verdict=old.verdict) if old else row

    def copy(self) -> Book:
        return Book(self.file, dict(self.readings), dict(self.rows))

    def take(self, part: Book, before: Book) -> None:
        """The rows that `part`, a copy made of `before`, has read since."""
        self.rows.update({n: r for n, r in part.rows.items() if before.rows.get(n) is not r})

    def save(self) -> None:
        write_whole(self.file, json.dumps({"readings": {n: asdict(r) for n, r in self.readings.items()}, "rows": {n: asdict(r) for n, r in self.rows.items()}}, indent=1) + "\n")


def moment(text: str) -> str:
    try:
        t = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise ListError(f"since is {text!r}: a moment is needed, as `git log -1 --format=%cI COMMIT` prints it, or a day") from None
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(file: Path) -> tuple[Watch, Book]:
    try:
        d = json.loads(file.read_text())
        if not isinstance(d, dict) or set(d) - {"about"} != {"since", "words", "repositories"}:
            raise ListError(f"{file} has exactly these fields: since, words, repositories")
        repos = d["repositories"]
        if not isinstance(repos, dict) or not repos:
            raise ListError(f"{file} names no repository")
        for name, paths in repos.items():
            if not re.fullmatch(r"[\w.-]+/[\w.-]+", name) or not isinstance(paths, list) or not all(isinstance(p, str) for p in paths):
                raise ListError(f"{file}: {name!r} must be owner/name with a list of paths")
        if not isinstance(d["words"], list) or not d["words"] or not all(isinstance(x, str) and x.strip() for x in d["words"]):
            raise ListError(f"{file}: words must name this model")
        watch = Watch(file, moment(str(d["since"])), tuple(x.lower() for x in d["words"]), {n: tuple(p) for n, p in repos.items()})
        book = Book(file.with_suffix(".rows.json"))
        if book.file.exists():
            b = json.loads(book.file.read_text())
            book.readings = {n: Reading(**r) for n, r in b["readings"].items()}
            book.rows = {n: Row(**(r | {"verdict": r["verdict"] and Verdict(**r["verdict"])})) for n, r in b["rows"].items()}
        return watch, book
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise ListError(f"cannot use {file} or what lies beside it: {e}") from None


def gh(*words: str) -> dict:
    try:
        r = subprocess.run(["gh", "api", *words], capture_output=True, text=True, timeout=120)
    except FileNotFoundError:
        raise NotRead("there is no gh here (https://cli.github.com)") from None
    except subprocess.TimeoutExpired:
        raise NotRead(f"no answer within 120 s: {words[0]}") from None
    if r.returncode:
        raise NotRead(" ".join((r.stderr or r.stdout).split())[:200] or f"gh ended with {r.returncode}: {words[0]}")
    return json.loads(r.stdout)


def ask(repo: str, what: str, after: str | None = None) -> dict:
    """One question to GitHub about a repository. `what` is the inner part, with $after where a list has pages."""
    owner, name = repo.split("/")
    query = "query($owner:String!,$name:String!" + (",$after:String" if "$after" in what else "") + "){repository(owner:$owner,name:$name){" + what + "}}"
    return gh("graphql", "-f", f"query={query}", "-f", f"owner={owner}", "-f", f"name={name}", *(("-f", f"after={after}") if after else ()))["data"]["repository"]


def nodes(repo: str, what: str, fields: str, inside: str = "%s") -> Iterator[dict]:
    """The entries of a list, page after page."""
    after = None
    while True:
        d = ask(repo, inside % (what.replace("(", "(after:$after,", 1) + "{pageInfo{hasNextPage endCursor}nodes{" + fields + "}}"), after)
        while "nodes" not in d:                       # the list lies as deep as `inside` says, alone on its way
            d = next(iter(d.values()))
        yield from d["nodes"]
        if not d["pageInfo"]["hasNextPage"]:
            return
        after = d["pageInfo"]["endCursor"]


def place(files: list[str]) -> str:
    """Where most of the files lie, four folders deep at most."""
    where = Counter("/".join(f.split("/")[:-1][:4]) or f for f in files)
    return where.most_common(1)[0][0] if where else "no file"


def login(x: dict | None) -> str:
    return (x or {}).get("login") or "?"


def requests(w: Watch, book: Book, repo: str, down_to: str, first: bool) -> str:
    newest = down_to
    for states in ("", "states:OPEN,") if first else ("",):
        for x in nodes(repo, f"pullRequests(first:50,{states}{NEWEST_FIRST})", REQUEST):
            if not states and x["updatedAt"] < down_to:
                break
            newest = max(newest, x["updatedAt"])
            if x["mergedAt"] and x["mergedAt"] < w.since:
                continue                              # in the commit we stand on
            shown, name = x["files"] or {"totalCount": -1, "nodes": []}, f"{repo}#{x['number']}"
            files = [f["path"] for f in shown["nodes"]]
            touches = w.touches(repo, [x["title"], x["headRefName"]], files)
            if not touches and len(files) < shown["totalCount"]:
                files = [f["path"] for f in nodes(repo, "files(first:100)", "path", f"pullRequest(number:{x['number']}){{%s}}")]
                touches = w.touches(repo, [], files)
            if not touches and len(files) != shown["totalCount"]:
                touches = "unseen"                    # GitHub shows 3,000 files and no more
            book.put(name, Row(repo, "request", x["headRefOid"], x["title"], login(x["author"]), x["state"].lower(), x["updatedAt"], touches, place(files), (x["headRepository"] or {}).get("nameWithOwner", "")))
    return newest


def commits(w: Watch, book: Book, repo: str) -> None:
    """What went into the main branch without a pull request."""
    fields = "oid committedDate messageHeadline author{user{login}}associatedPullRequests{totalCount}"
    for x in nodes(repo, f'history(first:100,since:"{w.since}")', fields, "defaultBranchRef{target{... on Commit{%s}}}"):
        name = f"{repo}@{x['oid'][:10]}"
        if x["associatedPullRequests"]["totalCount"] or name in book.rows:
            continue
        files = [f["filename"] for f in gh(f"repos/{repo}/commits/{x['oid']}")["files"]]
        touches = w.touches(repo, [x["messageHeadline"]], files) or ("unseen" if len(files) >= 300 else "")
        book.put(name, Row(repo, "commit", x["oid"], x["messageHeadline"], login(x["author"]["user"]), "merged", x["committedDate"], touches, place(files)))


def branches(w: Watch, book: Book, repo: str, parent: str) -> None:
    """Branches with work of their own that no pull request shows. `parent` is the repository of the list; in a fork of it `repo` is another."""
    main, shown = book.readings[parent].to, {r.head for _, r in rows(w, book, lambda r: bool(r.touches))}
    for x in nodes(repo, 'refs(refPrefix:"refs/heads/",first:100)', "name target{oid ... on Commit{committedDate messageHeadline author{user{login}}}}"):
        name, tip = f"{repo}:{x['name']}", x["target"]
        if tip["committedDate"] < w.since or tip["oid"] in {main, *shown} or (name in book.rows and book.rows[name].head == tip["oid"]):
            continue                                  # older than our base, or a row already: a pull request, or this branch as it was
        try:
            own = gh(f"repos/{repo}/compare/{main}...{tip['oid']}")
        except NotRead as e:
            if "No common ancestor" not in str(e):
                raise
            own = {"ahead_by": 1, "files": []}
        files = [f["filename"] for f in own["files"]]
        touches = (w.touches(parent, [x["name"], tip["messageHeadline"]], files) or ("unseen" if not files or len(files) >= 300 else "")) if own["ahead_by"] else ""
        book.put(name, Row(repo, "branch", tip["oid"], tip["messageHeadline"], login(tip["author"]["user"]), "open", tip["committedDate"], touches, place(files)))
        shown |= {tip["oid"]} if touches else set()


def issues(w: Watch, book: Book, repo: str, down_to: str, first: bool) -> None:
    for which in (f'filterBy:{{since:"{down_to}"}}', *(("states:OPEN",) if first else ())):
        for x in nodes(repo, f"issues(first:50,{which},{NEWEST_FIRST})", "number title state updatedAt author{login}body"):
            text = f"{x['title']}\n{x['body']}"
            if any(word in text.lower() for word in w.words) and FIGURE.search(text):
                book.put(f"{repo}#{x['number']}", Row(repo, "issue", x["updatedAt"], x["title"], login(x["author"]), x["state"].lower(), x["updatedAt"], "model", "figures for this model"))


def forks(w: Watch, book: Book) -> dict[str, str]:
    """The repositories of those who have a pull request for this model, each with the one on the list that it belongs to."""
    return {r.fork: r.repo for r in book.rows.values() if r.kind == "request" and r.touches == "model" and r.repo in w.repositories and r.fork and r.fork not in w.repositories}


def read_listed(w: Watch, book: Book, repo: str) -> None:
    before, began = book.readings.get(repo, Reading()), utc()
    down_to, first = before.newest or w.since, not before.at
    d = ask(repo, "licenseInfo{spdxId}defaultBranchRef{target{oid}}")
    now = Reading(began, d["defaultBranchRef"]["target"]["oid"], (d["licenseInfo"] or {}).get("spdxId") or "none", requests(w, book, repo, down_to, first))
    book.readings[repo] = replace(now, at="", failed="not read to its end")
    commits(w, book, repo)
    branches(w, book, repo, repo)
    issues(w, book, repo, down_to, first)
    book.readings[repo] = now


def read_fork(w: Watch, book: Book, repo: str, parent: str) -> None:
    began = utc()
    try:
        branches(w, book, repo, parent)
    except NotRead as e:
        if "Could not resolve to a Repository" not in str(e):
            raise                                     # else its owner took it away: there is no branch left to read
    book.readings[repo] = Reading(began, book.readings[parent].to)


def sweep(w: Watch, book: Book) -> int:
    """Every repository by itself, in a copy of the book; only what it has read is written into the book, by one at a time."""
    failed, writing = 0, threading.Lock()

    def one(repo: str, read: Callable[[Book], None]) -> None:
        nonlocal failed
        with writing:
            before = book.copy()
        part, lost = before.copy(), ""
        try:
            read(part)
        except NotRead as e:
            lost = str(e)
        with writing:
            book.take(part, before)
            if lost:
                book.readings[repo] = replace(before.readings.get(repo, Reading()), failed=f"{utc()} {lost}")
                failed += 1
                print(f"NOT READ  {repo}: {lost}", flush=True)
            else:
                book.readings[repo] = part.readings[repo]
                was, mine = {n: r.head for n, r in before.rows.items()}, {n: r for n, r in book.rows.items() if r.repo == repo}
                print(f"read      {repo} to {book.readings[repo].to[:10]}: {sum(was.get(n) != r.head for n, r in mine.items() if r.touches)} rows new or moved, {sum(not r.touches for r in mine.values())} not ours by their files", flush=True)
            book.save()

    with ThreadPoolExecutor(AT_ONCE) as pool:
        list(pool.map(lambda repo: one(repo, lambda part: read_listed(w, part, repo)), w.repositories))
        theirs = [(repo, parent) for repo, parent in sorted(forks(w, book).items()) if not book.readings[parent].failed]
        list(pool.map(lambda x: one(x[0], lambda part: read_fork(w, part, *x)), theirs))
    once(w, book)
    book.save()
    left = show(w, book)
    if failed:
        print(f"INCONCLUSIVE: {failed} not read; what is new there nobody knows")
    elif not left:
        print("every row is judged")
    return 3 if failed else 0


def wanted(w: Watch, book: Book) -> list[str]:
    return [*w.repositories, *sorted(forks(w, book))]


def rows(w: Watch, book: Book, keep: Callable[[Row], bool]) -> list[tuple[str, Row]]:
    """What names the model first, the newest first."""
    mine = set(wanted(w, book))
    newest = sorted(((n, r) for n, r in book.rows.items() if r.repo in mine and keep(r)), key=lambda x: x[1].day, reverse=True)
    return sorted(newest, key=lambda x: x[1].touches != "model")


def once(w: Watch, book: Book) -> None:
    """A commit that a request or another branch shows is not asked about twice: the branch without a verdict goes."""
    ours = rows(w, book, lambda r: bool(r.touches))
    shown = {r.head for _, r in ours if r.kind != "branch" or r.verdict}
    for name, r in ours:
        if r.kind == "branch" and not r.verdict:
            if r.head in shown:
                del book.rows[name]
            shown.add(r.head)


def line(name: str, r: Row) -> str:
    moved = f"\n          moved since it was judged: {r.verdict.word} at {r.verdict.head[:10]} ({r.verdict.why}), now {r.head[:10]}" if r.verdict and r.open and r.kind != "issue" else ""
    return f"  {name}  {r.touches}, {r.kind}, {r.state}, {r.by}, {r.day[:16]}: {r.title[:120]}{moved}"


def about(name: str, r: Row, words: tuple[str, ...]) -> bool:
    return not words or any(w in text.lower() for w in words for text in (name, r.title, r.place))


def show(w: Watch, book: Book, words: tuple[str, ...] = ()) -> list[str]:
    mine = rows(w, book, lambda r: r.open)
    left = [line(n, r) for n, r in mine if about(n, r, words)]
    if left:
        print("\n".join([f"{len(left)} rows are not judged:", *left]))
    if len(mine) > len(left):
        print(f"{len(mine) - len(left)} more are open and not about this")
    return left


def named(book: Book, names: str, folder: str) -> dict[str, Row]:
    """The rows that are meant: one for each name, or for a name with a star all that are open."""
    found: dict[str, Row] = {}
    for name in names.split(","):
        if name.endswith("*"):
            hits = {n: r for n, r in book.rows.items() if n.startswith(name[:-1]) and r.open and r.place.startswith(folder.rstrip("/"))}
            if not hits:
                raise ListError(f"{name}: no open row begins so" + (f" and has its files in {folder}" if folder else ""))
            found |= hits
            continue
        one = [n for n in book.rows if n == name or (name.isdigit() and n.endswith(f"#{name}"))]
        if len(one) != 1:
            raise ListError(f"{name}: {'no such row' if not one else 'which one: ' + ', '.join(one)}")
        found[one[0]] = book.rows[one[0]]
    return found


def judge(book: Book, names: str, word: str, why: str, at: str | None, folder: str) -> None:
    if word not in VERDICTS or not why.strip():
        raise ListError(f"a verdict is one of {', '.join(VERDICTS)}, with a reason that another reader can check")
    found = named(book, names, folder)
    if at is not None and not re.fullmatch(r"[0-9a-f]{7,40}", at):
        raise ListError(f"--at {at}: a commit is needed")
    for name, r in found.items():
        book.rows[name] = replace(r, verdict=Verdict(word, " ".join(why.split()), at or r.head, utc()))
        print(f"{name}: {word}" + (", and open: it has moved since" if book.rows[name].open else ""))
    book.save()


def check(w: Watch, book: Book, hours: float, words: tuple[str, ...]) -> int:
    unread, late, now = [], [], datetime.now(timezone.utc)
    for repo in wanted(w, book):
        r = book.readings.get(repo, Reading())
        if r.failed or not r.at:
            unread.append(f"  {repo}: {r.failed or 'never read'}")
        elif (age := (now - datetime.fromisoformat(r.at.replace("Z", "+00:00"))).total_seconds() / 3600) > hours:
            late.append(f"  {repo}: read {age:.1f} hours ago, {hours:g} are allowed")
    if unread:
        print("\n".join(["INCONCLUSIVE: not read, and that is not the same as nothing new", *unread]))
    if late:
        print("\n".join(["read too long ago (upstream.py sweep):", *late]))
    every = list(rows(w, book, lambda r: bool(r.touches)))
    if nobodys := [x for x in words if not any(about(n, r, (x,)) for n, r in every)]:
        print(f"no row of {len(every)} has {' or '.join(nobodys)} in its name, its title or its folder: nobody has worked on it, or they call it otherwise. Commas part the words")
    left = show(w, book, words)
    if waiting := [(n, r) for n, r in rows(w, book, lambda r: r.verdict is not None and not r.open and r.verdict.word == "later") if about(n, r, words)]:
        print("\n".join([f"{len(waiting)} fit and are not in yet; they come before anything of our own:", *(f"{line(n, r)}\n          {r.verdict.why}" for n, r in waiting if r.verdict)]))
    if unread:
        return 3
    if late or left:
        print("NOT YET: no builder starts")
        return 1
    n = Counter(r.verdict.word for name, r in rows(w, book, lambda r: r.verdict is not None and bool(r.touches)) if r.verdict and about(name, r, words))
    print(f"UPSTREAM IS READ AND JUDGED{' about ' + ', '.join(words) if words else ''}: {len(w.repositories)} on the list and {len(wanted(w, book)) - len(w.repositories)} forks; " + ", ".join(f"{n[v]} {v}" for v in VERDICTS))
    return 0


def table(w: Watch, book: Book) -> None:
    cell = lambda text: text.replace("|", "\\|")
    print("| Row | What | Who, state, last change | Verdict | Why |\n|---|---|---|---|---|")
    for n, r in rows(w, book, lambda r: bool(r.touches)):
        v = "**open**" if r.open else r.verdict.word if r.verdict else ""
        print(f"| {n} at {r.head[:10]} | {cell(r.title[:140])} ({r.touches}: {r.place}) | {r.by}, {r.state}, {r.day[:10]} | {v} | {cell(r.verdict.why) if r.verdict else ''}{f' (judged at {r.verdict.head[:10]})' if r.verdict and r.open else ''} |")
    print("\n| Repository | Read to | When | Licence, as GitHub sees it |\n|---|---|---|---|")
    for repo in wanted(w, book):
        g = book.readings.get(repo, Reading())
        print(f"| {repo} | {g.to[:10] or '-'} | {g.failed or g.at or 'never'} | {g.licence or 'as its parent'} |")
    others: dict[str, list[str]] = {}
    for n, r in rows(w, book, lambda r: not r.touches):
        others.setdefault(r.place, []).append(n if r.kind == "branch" else n[len(r.repo):])
    print(f"\nNot ours by their files, {sum(map(len, others.values()))}:\n" + "\n".join(f"- {p}: {', '.join(x)}" for p, x in sorted(others.items(), key=lambda x: -len(x[1]))))


def main(argv: list[str]) -> int:
    words, options = [], {"--list": "upstream.json", "--hours": "2", "--at": None, "--in": "", "--about": ""}
    rest = iter(argv)
    for x in rest:
        if x in options:
            options[x] = next(rest, None)
            if options[x] is None:
                print(f"{x} needs a value")
                return 2
        else:
            words.append(x)
    hours = re.fullmatch(r"\d+(\.\d+)?", options["--hours"] or "")
    if not hours or words not in (["sweep"], ["check"], ["table"]) and not (len(words) == 4 and words[0] == "judge"):
        print(__doc__)
        return 2
    file = Path(options["--list"] or "").expanduser().resolve()
    try:
        load(file)
        with open(file.with_suffix(".lock"), "w") as lock:   # a verdict that is given while a sweep runs waits for its end
            if words[0] in ("sweep", "judge"):
                fcntl.flock(lock, fcntl.LOCK_EX)
            watch, book = load(file)
            if words[0] == "sweep":
                return sweep(watch, book)
            if words[0] == "judge":
                judge(book, *words[1:], options["--at"], options["--in"] or "")
            elif words[0] == "check":
                return check(watch, book, float(hours[0]), tuple(x for x in (options["--about"] or "").lower().split(",") if x))
            else:
                table(watch, book)
            return 0
    except ListError as e:
        print(f"INCONCLUSIVE: {e}" if words[0] == "check" else f"NOT DONE: {e}")
        return 3 if words[0] == "check" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
