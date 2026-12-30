#!/usr/bin/env python3
"""Tiny mock OpenAI-compatible /v1/chat/completions server (stdlib only).

Used to test replay_cache.py without a model or GPU. It never touches the real
llama.cpp server. Behaviour:

  * always answers with content "mock content" and finish_reason "stop"
  * estimates prompt tokens from ~4 chars per token of messages+tools
  * if the request body has cache_prompt == true, reports a fake cache_n equal
    to the characters shared with the previously seen prompt (tokenised / 4)
  * emits fake llama.cpp-style timings so the replay output schema can be checked
  * appends every received request body to --log as JSONL when given
"""

from __future__ import annotations

import argparse
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MOCK_CONTENT = "mock content"
STATE = {"prev_text": None, "count": 0}
LOCK = threading.Lock()
LOG_PATH = None


def prompt_text_of(body: dict) -> str:
    """Pseudo-rendered prompt: message contents in order, plus tools.

    Deliberately excludes the JSON envelope so an unrelated prompt shares no
    prefix (more like a real chat template than comparing raw request JSON).
    """
    parts = []
    for message in body.get("messages") or []:
        content = message.get("content")
        if content is None:
            content = ""
        if not isinstance(content, str):
            content = json.dumps(content, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        tool_calls = message.get("tool_calls") or []
        extra = "" if not tool_calls else json.dumps(
            tool_calls, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        parts.append(f"{message.get('role')}:{content}:{extra}")
    tools = body.get("tools") or []
    if tools:
        parts.append("tools:" + json.dumps(tools, ensure_ascii=False, sort_keys=True,
                                            separators=(",", ":")))
    return "\n".join(parts)


def common_prefix_len(a: str, b: str) -> int:
    if not a or not b:
        return 0
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "mock-llama/1"

    def log_message(self, fmt, *args):  # keep stderr compact
        return

    def _send_json(self, status: int, payload: dict):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.rstrip("/") in ("/health", "/v1/models"):
            with LOCK:
                count = STATE["count"]
            self._send_json(200, {"status": "ok", "object": "list", "data": [], "requests": count})
        else:
            self._send_json(404, {"error": {"message": f"unknown path {self.path}"}})

    def do_POST(self):
        path = self.path.rstrip("/")
        if path not in ("/v1/chat/completions", "/chat/completions"):
            self._send_json(404, {"error": {"message": f"unknown path {self.path}"}})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            body = json.loads(raw.decode("utf-8"))
            if not isinstance(body, dict):
                raise ValueError("body is not an object")
            if body.get("stream") is True:
                raise ValueError("mock server only supports stream=false")
            if not body.get("messages"):
                raise ValueError("messages missing")
        except Exception as exc:
            self._send_json(400, {"error": {"message": f"invalid request: {exc}"}})
            return

        text = prompt_text_of(body)
        total_tokens = max(1, (len(text) + 3) // 4)
        cache_prompt = body.get("cache_prompt") is True
        with LOCK:
            STATE["count"] += 1
            n = STATE["count"]
            shared_chars = common_prefix_len(STATE["prev_text"] or "", text)
            STATE["prev_text"] = text
            if LOG_PATH:
                with open(LOG_PATH, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"n": n, "path": self.path, "body": body},
                                        ensure_ascii=False) + "\n")

        cached_tokens = min(total_tokens, shared_chars // 4) if cache_prompt else 0
        prompt_n = total_tokens - cached_tokens
        predicted_n = 16
        prompt_ms = round(50.0 + prompt_n * 1.5, 3)
        predicted_ms = 320.0
        payload = {
            "id": f"chatcmpl-mock-{n}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": body.get("model"),
            "system_fingerprint": "mock",
            "choices": [{
                "index": 0,
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": MOCK_CONTENT},
            }],
            "usage": {
                "prompt_tokens": total_tokens,
                "completion_tokens": predicted_n,
                "total_tokens": total_tokens + predicted_n,
                "prompt_tokens_details": {"cached_tokens": cached_tokens},
            },
            "timings": {
                "cache_n": cached_tokens,
                "prompt_n": prompt_n,
                "prompt_ms": prompt_ms,
                "prompt_per_token_ms": prompt_ms / max(prompt_n, 1),
                "prompt_per_second": 1000.0 * prompt_n / prompt_ms,
                "predicted_n": predicted_n,
                "predicted_ms": predicted_ms,
                "predicted_per_token_ms": predicted_ms / predicted_n,
                "predicted_per_second": 1000.0 * predicted_n / predicted_ms,
            },
        }
        print(f"mock request #{n} path={self.path} cache_prompt={cache_prompt} "
              f"total={total_tokens} cache_n={cached_tokens} prompt_n={prompt_n}",
              flush=True)
        self._send_json(200, payload)


class MockServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def main(argv=None):
    global LOG_PATH
    parser = argparse.ArgumentParser(description="Tiny mock OpenAI-compatible server for replay tests.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18999)
    parser.add_argument("--log", default=None, help="append received request bodies as JSONL")
    args = parser.parse_args(argv)
    LOG_PATH = args.log
    if LOG_PATH:
        with open(LOG_PATH, "w", encoding="utf-8"):
            pass
    server = MockServer((args.host, args.port), Handler)
    print(f"mock server listening on http://{args.host}:{args.port}/v1 (no model, no GPU)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
