#!/usr/bin/env python3
"""chat.py : one request to an OpenAI-like server, streamed and timed. bench.py and server_checks.py import it; standard library only."""
from __future__ import annotations

import http.client
import json
import re
import sysconfig
import time
import urllib.parse
from dataclasses import dataclass
from pathlib import Path


class ServerError(Exception):
    """The server refused or broke off. An error is never an answer: nothing is measured or compared on it."""


@dataclass(frozen=True)
class Answer:
    text: str                  # with the reasoning before it, when the server sends that apart
    finish: str                # stop, length, ... ; "cancelled" when we hung up
    first_s: float             # from sending to the first word
    end_s: float               # from sending to the last word
    longest_gap_s: float       # between two pieces of the answer
    prompt_tokens: int
    answer_tokens: int
    cached_tokens: int | None  # None: the server does not say

    @property
    def per_second(self) -> float:
        """The tokens after the first over the time after the first."""
        return (self.answer_tokens - 1) / (self.end_s - self.first_s) if self.answer_tokens > 1 and self.end_s > self.first_s else 0.0


class Server:
    def __init__(self, url: str, model: str = "", silent_s: float = 900) -> None:
        self.at = urllib.parse.urlsplit(url)
        self.silent_s = silent_s   # nothing for so long means it stands still: an error, not something to wait longer for
        self.model = model or self.get_json("/v1/models")["data"][0]["id"]

    def _open(self) -> http.client.HTTPConnection:
        kind = http.client.HTTPSConnection if self.at.scheme == "https" else http.client.HTTPConnection
        return kind(self.at.hostname or "127.0.0.1", self.at.port, timeout=self.silent_s)

    def get(self, path: str) -> str:
        c = self._open()
        try:
            c.request("GET", self.at.path.rstrip("/") + path)
            r = c.getresponse()
            body = r.read().decode(errors="replace")
            if r.status != 200:
                raise ServerError(f"GET {path}: {r.status}")
            return body
        finally:
            c.close()

    def get_json(self, path: str) -> dict:
        return json.loads(self.get(path))

    def counter(self, name: str) -> float | None:
        """The sum of one counter of a Prometheus page (vLLM and others have /metrics), None when there is none."""
        try:
            page = self.get("/metrics")
        except (ServerError, OSError):
            return None
        rows = re.findall(rf"^{re.escape(name)}(?:\{{[^}}]*\}})? ([-+.\deE]+)$", page, re.M)
        return sum(map(float, rows)) if rows else None

    def ask(self, messages: list[dict], max_tokens: int, temperature: float = 0, seed: int = 1, cancel_after: int | None = None, cancel_s: float | None = None, **more) -> Answer:
        """cancel_after: hang up after so many pieces of the answer. cancel_s: hang up when no word has come after so many seconds."""
        body = {"model": self.model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature, "seed": seed, "stream": True, "stream_options": {"include_usage": True}, **more}
        c = self._open()
        if cancel_s is not None:
            c.timeout = cancel_s
        start = last = time.monotonic()
        first = None
        words: list[str] = []
        finish, usage, gap = "", {}, 0.0

        def answer(how: str) -> Answer:
            cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
            return Answer("".join(words), how, (first or last) - start, last - start, gap, usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0), cached)

        try:
            c.request("POST", self.at.path.rstrip("/") + "/v1/chat/completions", json.dumps(body), {"Content-Type": "application/json"})
            r = c.getresponse()
            if r.status != 200:
                raise ServerError(f"{r.status}: {r.read(400).decode(errors='replace')}")
            for raw in r:
                line = raw.decode().strip()
                if not line.startswith("data:"):
                    continue
                if (data := line[5:].strip()) == "[DONE]":
                    break
                d = json.loads(data)
                if "error" in d:
                    raise ServerError(str(d["error"])[:400])
                usage = d.get("usage") or usage
                for choice in d.get("choices", []):
                    delta = choice.get("delta", {})
                    if piece := (delta.get("reasoning_content") or delta.get("reasoning") or "") + (delta.get("content") or ""):
                        now = time.monotonic()
                        gap = max(gap, now - last) if first else gap
                        first, last = first or now, now
                        words.append(piece)
                    finish = choice.get("finish_reason") or finish
                if cancel_after is not None and len(words) >= cancel_after:
                    return answer("cancelled")
            if not finish or not usage:
                raise ServerError("the stream ended without a finish reason or without counting the tokens")
            return answer(finish)
        except TimeoutError:
            if cancel_s is not None and first is None:
                return answer("cancelled")
            raise ServerError(f"nothing came for {c.timeout:g} s: it stands still") from None
        finally:
            c.close()


class Text:
    """Public text of any length: the sources of Python's own standard library. Every piece begins elsewhere and with a line of its own, so
    that no server has the beginning of it in its cache, not from an earlier call either."""

    def __init__(self) -> None:
        folder = Path(sysconfig.get_path("stdlib"))
        files = sorted(p for p in folder.rglob("*.py") if "site-packages" not in p.parts and "test" not in p.parts)
        self.all = "\n".join(p.read_text(errors="replace") for p in files)
        self.a_token = 3.3   # characters; bench.py measures it on the server's own count
        self.next = 0

    def piece(self, tokens: int) -> str:
        n = int(tokens * self.a_token)
        if n > len(self.all) // 2:
            raise ValueError(f"{tokens} tokens of public text are not here")
        start = self.next % (len(self.all) - n)
        self.next += n + 7919
        return f"# {time.time_ns()}\n" + self.all[start:start + n]
