#!/usr/bin/env python3
"""bench.py : the formal bench of a finished build. Reading, turns on a long chat, writing, several chats at once; every figure twice.

  bench.py run --url http://127.0.0.1:8000 --out DIR --quiet-file STATE/QUIET      goes on where it stopped; what is measured stays
  bench.py summary DIR                                                             writes DIR/SUMMARY.md and DIR/results.json again

  --reads 1000,16000,61000,128000    cold reads, tokens            --contexts 1000,61000,128000   lengths at which it writes
  --turns 900,4200 --turn-context 128000                           --kinds prose,law,code,reasoning
  --chats 1,2,3,4 --chat-context 8000                              --answer 400                   tokens an answer
  --passes 2                         the second pass in the opposite order, so that a slow drift shows as spread, not as a result
  --smi nvidia-smi                   "" = no card data (or a command that answers the same query)

What the numbers mean
  read       prompt tokens over the time to the first word, one request alone. COLD: every text begins with a line that no request had
             before, and the server's own count of cached tokens is looked at; a read that was partly in the cache is thrown away and
             said. (vLLM counts them for the caller only with --enable-prompt-tokens-details; the summary says when a server does not.)
  turn       time to the first word when so many NEW tokens follow a long chat that is still in the server's memory.
  write      tokens after the first over the time after the first, one request alone; greedy (temperature 0) and at temperature 1.
             With a drafter also milliseconds a round and tokens kept a round, from the server's counters (--rounds-metric): the
             speed of a round is the build's, the tokens kept depend on the text.
  together   the sum over the chats of what each one wrote a second, while all of them write.

A bench is made once, on the finished build, with nothing else on the machine: `cards.py quiet on` pauses all other work and makes
the file that --quiet-file names. If the file goes away the bench stops. Without it the summary says that nobody kept the machine quiet.
Only numbers and short digests of the answers are kept, no text. All prompts are public text (the sources of Python's library).
results.json has the figures by name (read_128000_read_per_s) and what a page must say beside them: bench_date, bench_words, turn_context,
chat_context, answer_tokens, passes.
Exit: 0 measured, 1 some figures failed and are missing, 2 usage, 3 there is not one figure or no server answers, 75 the machine is not quiet.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import statistics
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from campaign import utc, write_whole
from chat import Answer, Server, ServerError, Text

ASK = {"prose": "Write a calm short story of several long paragraphs about a lighthouse keeper who repairs an old radio. Do not use lists.",
       "law": "Explain at length, in full paragraphs, how a contract is formed, what consideration is, and when a promise binds without it.",
       "code": "Write a complete Python module with a class for an interval tree: insert, delete, overlap search, iteration, and unit tests for each.",
       "reasoning": "A tank has two inlets and one outlet. The first inlet fills it in 6 hours, the second in 4, the outlet empties it in 9. All open at noon with the tank a third full; at 13:00 the second inlet is shut for 40 minutes. When is the tank full? Think step by step and check the result in a second way."}


class Cards:
    """Power, clock, heat and memory once a second, so that every figure has those of its own seconds."""

    def __init__(self, smi: str) -> None:
        self.rows: list[tuple[float, int, float, float, float, float]] = []
        self.p = None
        if smi:
            self.p = subprocess.Popen([*smi.split(), "--query-gpu=index,power.draw,clocks.current.sm,temperature.gpu,memory.used", "--format=csv,noheader,nounits", "-l", "1"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        assert self.p is not None and self.p.stdout is not None
        for line in self.p.stdout:
            try:
                i, w, mhz, c, mib = (float(x) for x in line.split(","))
            except ValueError:
                continue
            self.rows.append((time.time(), int(i), w, mhz, c, mib))

    def during(self, start: float, end: float) -> dict[str, float]:
        mine = [r for r in self.rows if start <= r[0] <= end]
        if not mine:
            return {}
        return {"watts": round(statistics.mean(r[2] for r in mine)), "mhz": round(statistics.mean(r[3] for r in mine)), "hottest_c": max(r[4] for r in mine), "fullest_mib": max(r[5] for r in mine)}

    def close(self) -> None:
        if self.p is not None:
            self.p.terminate()
            self.p.wait()


class Bench:
    def __init__(self, a: argparse.Namespace) -> None:
        self.a, self.server, self.text = a, Server(a.url, a.model), Text()
        self.groups = a.out / "groups"
        self.groups.mkdir(parents=True, exist_ok=True)
        self.cards = Cards(a.smi)
        self.tells = False

    def documents(self, tokens: int, question: str) -> list[dict]:
        return [{"role": "user", "content": self.text.piece(tokens) + "\n\n---\n\n" + question}]

    def warm_up(self) -> None:
        """Two requests that nobody records. The first shows how many characters a token of this text has. The second is the same again:
        does the server say what it had in its cache?"""
        piece = self.text.piece(3000)
        ask = lambda: self.server.ask([{"role": "user", "content": piece + "\n\nOne word: which language is this?"}], 32)
        self.text.a_token = len(piece) / max(1, ask().prompt_tokens)
        self.tells = ask().cached_tokens is not None

    def read(self, tokens: int) -> dict:
        piece = self.text.piece(tokens)
        r = self.server.ask([{"role": "user", "content": piece + "\n\nIn one sentence: what does this text do?"}], 8)
        if r.cached_tokens is not None and r.cached_tokens > 0.01 * r.prompt_tokens:
            raise ServerError(f"not a cold read: {r.cached_tokens} of {r.prompt_tokens} tokens were in the cache")
        return {"tokens": r.prompt_tokens, "first_s": r.first_s, "read_per_s": r.prompt_tokens / r.first_s}

    def turn(self, new: int) -> dict:
        chat = self.documents(self.a.turn_context, "In two sentences: what is this text about?")
        first = self.server.ask(chat, 64)
        chat += [{"role": "assistant", "content": first.text or "It is source code."}, {"role": "user", "content": self.text.piece(new) + "\n\nIn one sentence: how does this part fit?"}]
        r = self.server.ask(chat, 32)
        added = r.prompt_tokens - first.prompt_tokens
        had = 0 if r.cached_tokens is None and self.tells else r.cached_tokens   # vLLM says nothing when it had nothing
        if had is not None and r.prompt_tokens - had > 2 * added + 600:
            raise ServerError(f"the chat was read again: {r.prompt_tokens - had} tokens for a turn of {added}")
        return {"tokens": added, "chat_tokens": r.prompt_tokens, "first_s": r.first_s}

    def written(self, r: Answer, rounds: float | None) -> dict:
        d = {"tokens": r.answer_tokens, "write_per_s": r.per_second, "finish": r.finish, "answer": hashlib.sha256(r.text.encode()).hexdigest()[:12]}
        if rounds:
            d |= {"ms_a_round": 1000 * (r.end_s - r.first_s) / rounds, "kept_a_round": r.answer_tokens / rounds}
        return d

    def write(self, kind: str, tokens: int, temperature: float) -> dict:
        chat = self.documents(tokens, ASK[kind])
        before = self.server.counter(self.a.rounds_metric)
        r = self.server.ask(chat, self.a.answer, temperature)
        after = self.server.counter(self.a.rounds_metric)
        return {"prompt_tokens": r.prompt_tokens, **self.written(r, after - before if before is not None and after is not None else None)}

    def together(self, n: int) -> dict:
        kinds = list(ASK)
        chats = [self.documents(self.a.chat_context, ASK[kinds[i % len(kinds)]]) for i in range(n)]
        for c in chats:   # read beforehand, so that they write at the same time
            self.server.ask(c, 1)
        got: list[Answer | Exception] = [ServerError("no answer")] * n

        def one(i: int) -> None:
            try:
                got[i] = self.server.ask(chats[i], self.a.answer)
            except Exception as e:   # carried to the main thread, which raises it
                got[i] = e

        threads = [threading.Thread(target=one, args=(i,)) for i in range(n)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        answers = []
        for x in got:
            if isinstance(x, Exception):
                raise ServerError(f"one of {n} chats: {x}")
            answers.append(x)
        speeds = [r.per_second for r in answers]
        return {"write_per_s": sum(speeds), "slowest_per_s": min(speeds), "fastest_per_s": max(speeds), "first_s": max(r.first_s for r in answers)}

    def plan(self) -> list[tuple[str, Callable[[], dict]]]:
        a = self.a
        one = [(f"read {n}", lambda n=n: self.read(n)) for n in a.reads]
        one += [(f"turn {n}", lambda n=n: self.turn(n)) for n in a.turns]
        one += [(f"write {k} {c} {t:g}", lambda k=k, c=c, t=t: self.write(k, c, t)) for c in a.contexts for k in a.kinds for t in (0.0, 1.0)]
        return one + [(f"together {n}", lambda n=n: self.together(n)) for n in a.chats]

    def run(self) -> int:
        a = self.a
        quiet = lambda: a.quiet_file is None or a.quiet_file.exists()
        if not quiet():
            print(f"{a.quiet_file} is not there: pause the other work first (cards.py quiet on)")
            return 75
        about = {"model": self.server.model, "begun": utc(), "quiet": a.quiet_file is not None, "passes": a.passes, "answer": a.answer, "turn_context": a.turn_context, "chat_context": a.chat_context, "words": a.words}
        if not (a.out / "about.json").exists():
            write_whole(a.out / "about.json", json.dumps(about, indent=1) + "\n")
        todo = [(p, name, act) for p in range(1, a.passes + 1) for name, act in (self.plan() if p % 2 else self.plan()[::-1])]
        file = lambda p, name: self.groups / f"{name.replace(' ', '-')}.{p}.json"
        todo = [x for x in todo if not file(x[0], x[1]).exists()]
        print(f"{len(todo)} figures to measure", flush=True)
        if todo:
            self.warm_up()
        failed = 0
        for p, name, act in todo:
            start = time.time()
            try:
                values = act()
            except (ServerError, OSError, ValueError) as e:
                failed += 1
                print(f"{utc()} {name} ({p}): FAILED, no figure: {e}", flush=True)
                continue
            if not quiet():
                print(f"{a.quiet_file} went away during `{name}`: that figure is thrown away, the bench stops")
                return 75
            row = {"name": name, "pass": p, "utc": utc(), "values": values, "cards": self.cards.during(start, time.time()), "load": round(os.getloadavg()[0], 1), "tells_cached": self.tells}
            write_whole(file(p, name), json.dumps(row, indent=1) + "\n")
            print(f"{utc()} {name} ({p}): " + ", ".join(f"{k} {v:.4g}" if isinstance(v, float) else f"{k} {v}" for k, v in values.items()), flush=True)
        self.cards.close()
        if not summary(a.out) and not failed:
            print("NO FIGURE: nothing was asked for")
            return 3
        print(f"{a.out / 'SUMMARY.md'}" + (f"; {failed} figures FAILED and are missing in it: run it again" if failed else ""))
        return 1 if failed else 0


def number(x: float) -> str:
    return f"{x:,.0f}" if abs(x) >= 1000 else f"{x:.0f}" if abs(x) >= 200 else f"{x:.1f}" if abs(x) >= 10 else f"{x:.2f}"


def summary(out: Path) -> int:
    """Writes the two files, and gives the number of runs they rest on."""
    about = json.loads((out / "about.json").read_text())
    rows = [json.loads(p.read_text()) for p in sorted((out / "groups").glob("*.json"))]
    by: dict[str, list[dict]] = collections.defaultdict(list)
    for r in rows:
        by[r["name"]].append(r)
    flat: dict[str, float | str] = {"bench_date": about["begun"][:10], "bench_words": about["words"], "turn_context": about["turn_context"], "chat_context": about["chat_context"], "answer_tokens": about["answer"], "passes": about["passes"]}

    def cell(name: str, key: str) -> str:
        got = [r["values"][key] for r in by[name] if key in r["values"]]
        if not got:
            return "-"
        flat[f"{name.replace(' ', '_')}_{key}"] = round(statistics.mean(got), 4)
        return number(statistics.mean(got)) + (f" [{number(min(got))} to {number(max(got))}]" if len(got) > 1 else " (one run)")

    def count(name: str, key: str) -> str:
        return f"{statistics.mean(r['values'][key] for r in by[name]):,.0f}"

    def cards(name: str) -> str:
        got = [r["cards"] for r in by[name] if r["cards"]]
        return f"{statistics.mean(x['watts'] for x in got):.0f} W, {statistics.mean(x['mhz'] for x in got):.0f} MHz, {max(x['hottest_c'] for x in got):.0f} C, {max(x['fullest_mib'] for x in got):,.0f} MiB" if got else "-"

    def table(kind: str, head: list[str], line: Callable[[str], list[str]]) -> list[str]:
        names = sorted((n for n in by if n.split()[0] == kind), key=lambda n: [(0, int(w), "") if w.isdigit() else (1, 0, w) for w in n.split()])
        return ["| " + " | ".join([*head, "cards: mean power and clock, hottest, fullest"]) + " |", "|" + "---|" * (len(head) + 1)] + ["| " + " | ".join([*line(n), cards(n)]) + " |" for n in names] + [""] if names else []

    text = [f"# Bench of {about['model']}", "", f"Begun {about['begun']}. {about['words']}".strip(), "",
            "Each figure is the mean of its runs, with the lowest and the highest. " + ("The rest of the machine was kept quiet." if about["quiet"] else "NOBODY KEPT THE MACHINE QUIET: these figures are not for publication."), ""]
    if body := table("read", ["cold read, tokens", "tokens a second", "first word after, s"], lambda n: [count(n, "tokens"), cell(n, "read_per_s"), cell(n, "first_s")]):
        text += ["## Reading, one request", "", *body]
    if body := table("turn", [f"new tokens after a chat of about {about['turn_context']:,}", "first word after, s"], lambda n: [count(n, "tokens"), cell(n, "first_s")]):
        text += ["## A turn on a long chat", "", *body]
    if body := table("write", ["text", "chat, tokens", "", "tokens a second", "ms a round", "tokens kept a round"], lambda n: [n.split()[1], count(n, "prompt_tokens"), "greedy" if n.endswith(" 0") else "temperature 1", cell(n, "write_per_s"), cell(n, "ms_a_round"), cell(n, "kept_a_round")]):
        text += [f"## Writing, one request, {about['answer']} tokens", "", *body]
    if body := table("together", ["chats at once", "tokens a second in sum", "slowest chat", "fastest chat"], lambda n: [n.split()[1], cell(n, "write_per_s"), cell(n, "slowest_per_s"), cell(n, "fastest_per_s")]):
        text += [f"## Several chats writing at once, {about['chat_context']:,} tokens each", "", *body]
    if not all(r.get("tells_cached", True) for r in rows):
        text += ["The server does not say how many tokens of a request it had in its cache (vLLM: `--enable-prompt-tokens-details`). The reads are cold all the same: each text began with a line that no request had before. Whether a turn found its chat in the cache was not seen.", ""]
    wanted = about["passes"]
    if short := sorted(n for n in by if len(by[n]) < wanted):
        text += [f"Not measured {wanted} times: {', '.join(short)}.", ""]
    write_whole(out / "SUMMARY.md", "\n".join(text))
    write_whole(out / "results.json", json.dumps(flat, indent=1) + "\n")
    return len(rows)


def whole(text: str) -> list[int]:
    return [int(x) for x in text.split(",") if x.strip()]


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "summary":
        if not (Path(argv[1]) / "about.json").exists() or not summary(Path(argv[1])):
            print(f"NO FIGURE: nothing was measured in {argv[1]}")
            return 3
        print(Path(argv[1]) / "SUMMARY.md")
        return 0
    if not argv or argv[0] != "run":
        print(__doc__)
        return 2
    p = argparse.ArgumentParser(description="The formal bench. The full text: head of this file.")
    p.add_argument("--url", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--model", default="")
    p.add_argument("--quiet-file", type=Path)
    p.add_argument("--reads", type=whole, default=[1000, 16000, 61000, 128000])
    p.add_argument("--turns", type=whole, default=[900, 4200])
    p.add_argument("--turn-context", type=int, default=128000)
    p.add_argument("--contexts", type=whole, default=[1000, 61000, 128000])
    p.add_argument("--kinds", type=lambda s: s.split(","), default=list(ASK))
    p.add_argument("--chats", type=whole, default=[1, 2, 3, 4])
    p.add_argument("--chat-context", type=int, default=8000)
    p.add_argument("--answer", type=int, default=400)
    p.add_argument("--passes", type=int, default=2)
    p.add_argument("--smi", default="nvidia-smi")
    p.add_argument("--rounds-metric", default="vllm:spec_decode_num_drafts_total")
    p.add_argument("--words", default="", help="hardware, power, clocks, build: one sentence for the head of the summary")
    a = p.parse_args(argv[1:])
    if unknown := set(a.kinds) - set(ASK):
        p.error(f"kinds are {', '.join(ASK)}; not {min(unknown)}")
    try:
        return Bench(a).run()
    except (ConnectionError, ServerError) as e:         # before the first figure; what goes wrong at one of them is told with it
        print(f"INCONCLUSIVE: no server answers at {a.url} ({e}). Is it still loading?")
        return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
