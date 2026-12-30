"""A pretended server for the tests: reads and writes at known speeds, so that the right figures are known beforehand. It also keeps its own
times of every answer, and how late the machine woke it: on a busy machine a pause of 4 ms can take 100."""
import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

A_TOKEN = 4          # characters
READ_PER_S = 200_000
PIECE_S = 0.004      # between two pieces of an answer; two tokens a piece: a drafter that keeps two a round


class Stub(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, **faults) -> None:
        super().__init__(("127.0.0.1", 0), Handler)
        self.faults, self.rounds, self.seen, self.lock, self.running = faults, 0, [], threading.Lock(), 0
        self.notes: list[dict[str, float]] = []   # of each streamed answer: tokens, cached, words; seconds to the first piece, from it to the last
        self.late = 0.0                           # the longest that a pause took beyond what was asked
        self.url = f"http://127.0.0.1:{self.server_port}"
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def stop(self) -> None:
        self.shutdown()
        self.server_close()


class Handler(BaseHTTPRequestHandler):
    server: Stub

    def log_message(self, *a) -> None:
        pass

    def answer(self, code: int, kind: str, body: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body.encode())))
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self) -> None:
        s = self.server
        if self.path == "/v1/models":
            return self.answer(200, "application/json", json.dumps({"data": [{"id": "stub"}]}))
        if self.path == "/metrics":
            return self.answer(200, "text/plain", f'# HELP x\nvllm:spec_decode_num_drafts_total{{model_name="stub"}} {float(s.rounds)}\nvllm:num_requests_running{{model_name="stub"}} {float(s.running)}\n')
        self.answer(404, "text/plain", "no")

    def pause(self, seconds: float) -> None:
        begin = time.monotonic()
        time.sleep(seconds)
        late = time.monotonic() - begin - seconds
        with self.server.lock:
            self.server.late = max(self.server.late, late)

    def do_POST(self) -> None:
        s = self.server
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.received = time.monotonic()
        prompt = "".join(f"<{m['role']}>{m['content']}" for m in d["messages"])
        tokens = len(prompt) // A_TOKEN
        with s.lock:
            cached = max((common(prompt, old) for old in s.seen), default=0) // A_TOKEN if not s.faults.get("no_cache") else 0
            s.seen.append(prompt)
            s.running += 1
        if s.faults.get("always_cached"):
            cached = tokens // 2
        try:
            self.pause((tokens - cached) / s.faults.get("read_per_s", READ_PER_S))
            self.write_out(d, prompt, tokens, cached)
        except (BrokenPipeError, ConnectionResetError):
            if s.faults.get("dies_when_cancelled"):
                s.faults["dead"] = True
        finally:
            with s.lock:
                s.running -= 1 if not s.faults.get("leaks") else 0

    def write_out(self, d: dict, prompt: str, tokens: int, cached: int) -> None:
        s = self.server
        if s.faults.get("dead"):
            return self.answer(500, "text/plain", "engine dead")
        last = d["messages"][-1]["content"][-300:]
        drawn = d.get("seed", 0) if d.get("temperature") and not s.faults.get("always_greedy") else 0
        words = [f"w{((sum(last.encode()) + s.faults.get('shift', 0) + drawn) * (i + 1)) % 997} " for i in range(d["max_tokens"])]
        if "response_format" in d:
            words = ['{"title": "a', ' b", "year', '": 1999}'] if not s.faults.get("bad_json") else ['{"title": ']
        if boat := re.search(r"My boat is called (\S+)\. ", prompt):   # server_checks.py asks this name back
            low, high = s.faults.get("wrong_rows", (0, 0))
            words = [boat[1]] if not low <= tokens < high else ["1234-", "NOBODY"]
            if s.faults.get("declines"):
                words = ["I can't ", "provide ", "that ", "name."]
            if s.faults.get("thinks_aloud"):
                words = ["hm "] * d["max_tokens"]
        if s.faults.get("mixes_chats") and s.running > 1:
            words = ["x"] + words[1:]
        usage = {"prompt_tokens": tokens, "completion_tokens": len(words)}
        if cached and not s.faults.get("silent_cache"):   # as vLLM does it: nothing about a cache that had nothing
            usage["prompt_tokens_details"] = {"cached_tokens": cached}
        finish = "length" if len(words) == d["max_tokens"] else "stop"
        if not d.get("stream"):
            words = words[:-1] if s.faults.get("whole_is_short") else words
            return self.answer(200, "application/json", json.dumps({"choices": [{"message": {"content": "".join(words)}, "finish_reason": finish}], "usage": usage}))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        first = 0.0
        for i in range(0, len(words), 2):
            if i:
                self.pause(s.faults.get("piece_s", PIECE_S))
            self.event({"choices": [{"delta": {"content": "".join(words[i:i + 2])}, "finish_reason": None}]})
            first = first or time.monotonic()
            with s.lock:
                s.rounds += 1
        with s.lock:
            s.notes.append({"tokens": tokens, "cached": cached, "words": len(words), "first": first - self.received, "writing": time.monotonic() - first})
        self.event({"choices": [{"delta": {}, "finish_reason": finish}]})
        self.event({"choices": [], "usage": usage})
        self.wfile.write(b"data: [DONE]\n\n")

    def event(self, d: dict) -> None:
        self.wfile.write(f"data: {json.dumps(d)}\n\n".encode())
        self.wfile.flush()


def common(a: str, b: str) -> int:
    n = min(len(a), len(b))
    if a[:n] == b[:n]:
        return n
    low, high = 0, n
    while low < high:
        mid = (low + high + 1) // 2
        low, high = (mid, high) if a[:mid] == b[:mid] else (low, mid - 1)
    return low
