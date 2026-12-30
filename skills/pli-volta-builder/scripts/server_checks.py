#!/usr/bin/env python3
"""server_checks.py : does the server behave, apart from being right and fast? Before a build serves, on the test port.

  server_checks.py --url http://127.0.0.1:8001 [--model NAME] [--callers 4] [--long 60000] [--sizes LIST] [--only NAME,NAME] [--moves]
                   [--keep FILE [--drawn]]

  alone      the same greedy question twice gives the same words
  whole      the streamed answer and the answer in one piece are the same words
  form       an answer that must be JSON of a given form is JSON of that form
  callers    several at once: each gets exactly what it gets alone. A server whose sums depend on who else is there (batched
             writing) moves the last bit: with --moves it is enough that every answer comes and is as long as alone
  beside     a chat that writes while another reads a long text: the same words as alone; the longest silence is told
  hang-up    a caller who hangs up in the middle of an answer, and one in the middle of a long read: the next caller is served as
             before, and the server counts nobody as still running
  limits     a stop at max_tokens is reported as such, and one token is one token
  sizes      a made-up name from the first sentence comes back at the end of prompts of many lengths: every fourth from the shortest to
             300 tokens, every fortieth to 1,400. A kernel for few rows and one for many meet at some length, and a fault there shows at
             no other: put a few lengths around each limit of yours on the list (--sizes 20-300:4,340-1400:40,2040-2056:2). What was said
             instead is shown. Read it before you look for a fault: a model may decline to repeat what looks to it like a secret
  keep       with --keep FILE: eight fixed questions and three reads (1,000, 8,000 and --long tokens of public text), greedy, up to 300 tokens
             each. The answers go into FILE, and `identity_judge.py ONE.json OTHER.json` lays those of two launches side by side.
             --drawn: the questions alone, at temperature 0.8 with three fixed seeds, for a change in the code that draws a word: a greedy
             request never goes there. Keep twice from one launch first: if those two differ, drawn answers cannot judge on this server

Each is PASS, FAIL or INCONCLUSIVE (it could not be seen; never a pass). A refused request, an error in the stream or a silence is a FAIL
with the server's own words, never an answer to compare: a test that only ever saw errors would call two errors "the same".
Not seen from here, do it by hand: start twice, stop with the signal your launcher uses and see that every card is empty and no
process is left; fill every slot to its longest chat while watching the memory; restart with the conversation store and go on in a
chat. Exit: 0 all pass, 1 a FAIL, 3 INCONCLUSIVE, 2 usage.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import random
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chat import Answer, Server, ServerError, Text

QUESTIONS = ["Name five rivers in Europe and one fact about each.", "Write a short Python function that merges two sorted lists.",
             "Explain in four sentences what a promissory note is.", "What is 17 times 23? Show the steps.",
             "Describe a harbour at dawn in one paragraph.", "List the planets with their number of moons.",
             "Give three reasons to write tests before code.", "Summarize how a steam engine works."]
NAMES = "HERON MAPLE COBALT WILLOW GRANITE OTTER JUNIPER FALCON CEDAR PEWTER MARLIN ASPEN COPPER RAVEN".split()
FILLER = ("they said that this mill will turn when rain came down from high land some days four boys come here with corn then walk back home "
          "with full bags next week that same road must hold much more snow than last year each door kept open till late noon when cold wind "
          "blew over hill").split()   # common words of four letters are one token each in most vocabularies: a length is met to a token or two
FORM = {"type": "object", "properties": {"title": {"type": "string"}, "year": {"type": "integer"}}, "required": ["title", "year"], "additionalProperties": False}


class Failed(Exception):
    pass


class Unseen(Exception):
    pass


def same(a: str, b: str, words: str) -> str:
    if not a.strip():
        raise Unseen("the answer is empty: there is nothing to compare")
    if a != b:
        n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        raise Failed(f"{words}: different from character {n} of {len(a)}")
    return f"{words}: {len(a)} characters"


def user(text: str) -> list[dict]:
    return [{"role": "user", "content": text}]


def lengths(text: str) -> list[int]:
    """`20-300:4,512` is 20, 24, 28 ... 300 and 512."""
    got: set[int] = set()
    for part in text.split(","):
        span, _, step = part.partition(":")
        low, _, high = span.partition("-")
        got |= set(range(int(low), int(high or low) + 1, int(step or 1)))
    return sorted(got)


class Checks:
    def __init__(self, a: argparse.Namespace) -> None:
        self.s, self.a, self.text = Server(a.url, a.model, silent_s=a.silent), a, Text()
        self.alone_answers: dict[int, Answer] = {}

    def by_itself(self, i: int) -> Answer:
        if i not in self.alone_answers:
            self.alone_answers[i] = self.s.ask(user(QUESTIONS[i]), 120)
        return self.alone_answers[i]

    def alone(self) -> str:
        return same(self.by_itself(0).text, self.s.ask(user(QUESTIONS[0]), 120).text, "twice the same")

    def whole(self) -> str:
        c = self.s._open()
        try:
            c.request("POST", self.s.at.path.rstrip("/") + "/v1/chat/completions", json.dumps({"model": self.s.model, "messages": user(QUESTIONS[0]), "max_tokens": 120, "temperature": 0, "seed": 1}), {"Content-Type": "application/json"})
            r = c.getresponse()
            body = r.read().decode(errors="replace")
        finally:
            c.close()
        if r.status != 200:
            raise Failed(f"{r.status}: {body[:200]}")
        m = json.loads(body)["choices"][0]["message"]
        return same(self.by_itself(0).text, (m.get("reasoning_content") or m.get("reasoning") or "") + (m.get("content") or ""), "streamed and whole")

    def form(self) -> str:
        r = self.s.ask(user("Name one novel and the year it came out."), 400, response_format={"type": "json_schema", "json_schema": {"name": "novel", "schema": FORM, "strict": True}})
        text = r.text[r.text.find("{"):]
        try:
            d = json.loads(text)
        except ValueError:
            raise Failed(f"not JSON: {r.text[-80:]!r}, finish {r.finish}") from None
        if set(d) != {"title", "year"} or not isinstance(d["title"], str) or not isinstance(d["year"], int):
            raise Failed(f"JSON of another form: {sorted(d)}")
        return "JSON of the form that was asked for"

    def at_once(self, acts: list[Callable[[], Answer]]) -> list[Answer]:
        got: list[Answer | Exception] = [ServerError("no answer")] * len(acts)

        def one(i: int) -> None:
            try:
                got[i] = acts[i]()
            except Exception as e:   # carried to the main thread, which raises it
                got[i] = e

        threads = [threading.Thread(target=one, args=(i,)) for i in range(len(acts))]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        for x in got:
            if isinstance(x, Exception):
                raise Failed(f"one of {len(acts)} at once: {x}")
        return [x for x in got if isinstance(x, Answer)]

    def callers(self) -> str:
        n = self.a.callers
        want = [self.by_itself(i % len(QUESTIONS)) for i in range(n)]
        got = self.at_once([lambda i=i: self.s.ask(user(QUESTIONS[i % len(QUESTIONS)]), 120) for i in range(n)])
        for i, (w, g) in enumerate(zip(want, got)):
            if self.a.moves:
                if g.finish != w.finish or not g.text.strip():
                    raise Failed(f"caller {i + 1}: ended with {g.finish}, alone with {w.finish}")
            else:
                same(w.text, g.text, f"caller {i + 1} of {n}")
        return f"{n} at once, " + ("every answer came whole" if self.a.moves else "each as alone")

    def beside(self) -> str:
        question = user(QUESTIONS[4] + " Then describe the same harbour at night, at noon and in a storm.")
        want = self.s.ask(question, 300)
        long = user(self.text.piece(self.a.long) + "\n\nIn one sentence: what does this text do?")
        writer, reader = self.at_once([lambda: self.s.ask(question, 300), lambda: self.s.ask(long, 16)])
        if writer.end_s < 0.2 * reader.first_s:
            raise Unseen(f"the writer was done after {writer.end_s:.1f} s of a read of {reader.first_s:.1f}: give a shorter --long")
        if not self.a.moves:
            same(want.text, writer.text, "beside a read")
        return f"written beside a read of {reader.prompt_tokens:,} tokens; longest silence {writer.longest_gap_s:.2f} s, alone {want.longest_gap_s:.2f}"

    def hang_up(self) -> str:
        want = self.by_itself(1)
        half = self.s.ask(user(QUESTIONS[5] + " Write a long paragraph about each."), 600, cancel_after=5)
        if half.finish != "cancelled":
            raise Unseen("the answer was over before we could hang up")
        in_read = self.s.ask(user(self.text.piece(self.a.long) + "\n\nWhat is this?"), 16, cancel_s=0.05)
        seen = "in an answer and in a read" if in_read.finish == "cancelled" else "in an answer (the read was over at once)"
        got = self.s.ask(user(QUESTIONS[1]), 120)
        if not self.a.moves:
            same(want.text, got.text, "the next caller after a hang-up")
        for _ in range(100):   # the server notices a hang-up at its next step
            running = self.s.counter("vllm:num_requests_running")
            if not running:
                break
            time.sleep(0.1)
        if running:
            raise Failed(f"{running:g} requests still count as running 10 s after everybody hung up")
        return f"hung up {seen}; the next caller was served as before" + ("" if running == 0 else "; the server does not say who is running")

    def limits(self) -> str:
        r = self.s.ask(user(QUESTIONS[5]), 7)
        one = self.s.ask(user(QUESTIONS[5]), 1)
        if (r.finish, r.answer_tokens, one.answer_tokens) != ("length", 7, 1):
            raise Failed(f"asked for 7 and 1 tokens, got {r.answer_tokens} ({r.finish}) and {one.answer_tokens}")
        return "7 tokens and 1 token, reported as cut off"

    def keep(self) -> str:
        """Written only when every answer has come: with one missing it would be no measure."""
        if self.a.drawn:
            asks = [(q, 0.8, seed) for q in QUESTIONS for seed in (1, 7, 1234)]
        else:
            reads = [self.text.all[k * 100_003:][: int(n * self.text.a_token)] + "\n\nWhat does this text do? Answer in a paragraph." for k, n in enumerate((1000, 8000, self.a.long), 1)]
            asks = [(q, 0, 1) for q in QUESTIONS + reads]
        kept = []
        for i, (q, temperature, seed) in enumerate(asks, 1):
            r = self.s.ask(user(q), 300, temperature=temperature, seed=seed)
            if not r.text.strip():
                raise Unseen(f"answer {i} is empty")
            kept.append({"id": f"{i}: {q.splitlines()[-1][:40]}", "prompt_sha256": hashlib.sha256(q.encode()).hexdigest(), "text": r.text, "finish_reason": r.finish})
        if self.a.drawn and len({x["text"] for x in kept}) == len(QUESTIONS):
            raise Unseen("three seeds, the same words to every question: nothing shows that this server draws")
        self.a.keep.write_text(json.dumps({"prompts": kept}, indent=1) + "\n")
        return f"{len(kept)} answers, {sum(len(x['text']) for x in kept):,} characters, are in {self.a.keep}"

    def sizes(self) -> str:
        def ask(words: int) -> tuple[int, str, Answer]:
            name, at = f"{random.randrange(1000, 10000)}-{random.choice(NAMES)}", random.randrange(len(FILLER))   # new every time: nothing is in a cache
            text = " ".join(itertools.islice(itertools.cycle(FILLER), at, at + words))
            r = self.s.ask(user(f"My boat is called {name}. {text}\n\nWhat is my boat called? Answer with its name only."), 200)
            return r.prompt_tokens, name, r

        shortest, longer = ask(0), ask(400)   # how many tokens has a word?
        if longer[0] <= shortest[0]:
            raise Unseen(f"400 words more, and the server counts {longer[0]} tokens in place of {shortest[0]}")
        a_word = (longer[0] - shortest[0]) / 400
        asked = sorted([shortest, longer, *(ask(round((n - shortest[0]) / a_word)) for n in self.a.sizes if n > shortest[0])], key=lambda x: x[0])
        missing = [name not in r.text for _, name, r in asked]
        if not any(missing):
            return f"{len(asked)} lengths from {asked[0][0]:,} to {asked[-1][0]:,} tokens, and the name came back every time"
        spans = [[asked[i][0] for i in group] for gone, group in itertools.groupby(range(len(asked)), key=lambda i: missing[i]) if gone]
        where = ", ".join(f"{s[0]}" + (f" to {s[-1]}" if len(s) > 1 else "") for s in spans)
        wrong = [x for x, gone in zip(asked, missing) if gone]
        said = "; ".join(f"at {n} it was {name} and the answer {r.text[:100]!r}" for n, name, r in wrong[:3])
        words = f"no name at {where} tokens, {len(wrong)} of {len(asked)} lengths: {said}"
        if all(r.finish == "length" for _, _, r in wrong):
            raise Unseen(f"{words} (every one cut off after 200 tokens)")
        raise Failed(words)


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    p = argparse.ArgumentParser(description="Does the server behave? The full text: head of this file.")
    p.add_argument("--url", required=True)
    p.add_argument("--model", default="")
    p.add_argument("--callers", type=int, default=4)
    p.add_argument("--long", type=int, default=60000, help="tokens of the long read")
    p.add_argument("--sizes", type=lengths, default="20-300:4,340-1400:40", help="lengths of a prompt in tokens, FROM-TO:STEP or single ones")
    p.add_argument("--silent", type=float, default=60, help="nothing for so many seconds is standing still")
    p.add_argument("--moves", action="store_true")
    p.add_argument("--only", default="")
    p.add_argument("--keep", type=Path, help="a new file for the answers")
    p.add_argument("--drawn", action="store_true", help="with --keep: drawn answers with fixed seeds in place of greedy ones")
    a = p.parse_args(argv)
    if a.drawn and not a.keep:
        p.error("--drawn says which answers --keep keeps")
    if a.keep and a.keep.exists():
        p.error(f"--keep: {a.keep} is there already, and what a launch has kept is not written over")
    if a.callers < 2:
        p.error("--callers: two or more, or nobody is there at the same time")
    try:
        c = Checks(a)
    except (ServerError, OSError, ValueError, KeyError) as e:
        print(f"no server at {a.url}: {e}")
        return 2
    all_checks = {"alone": c.alone, "whole": c.whole, "form": c.form, "callers": c.callers, "beside": c.beside, "hang-up": c.hang_up, "limits": c.limits, "sizes": c.sizes}
    names = a.only.split(",") if a.only else list(all_checks)
    if a.keep:
        all_checks["keep"] = c.keep
        names.append("keep")
    if unknown := set(names) - set(all_checks):
        print(f"no check is called {min(unknown)}; there are {', '.join(all_checks)}")
        return 2
    words = []
    for n in names:
        try:
            word, text = "PASS", all_checks[n]()
        except (Failed, ServerError, OSError) as e:
            word, text = "FAIL", str(e)
        except Unseen as e:
            word, text = "INCONCLUSIVE", str(e)
        words.append(word)
        print(f"{word:12} {n}: {text}", flush=True)
    return 1 if "FAIL" in words else 3 if "INCONCLUSIVE" in words else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
