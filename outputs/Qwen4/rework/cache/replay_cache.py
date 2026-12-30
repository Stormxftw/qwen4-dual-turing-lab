#!/usr/bin/env python3
"""Replay archived Qwen4 (llama.cpp) agent requests with prompt caching off vs on.

For each turn-*/request.json (sorted numerically) the archived body is POSTed to
{base_url}/chat/completions with only these changes:

  * cache_prompt = (mode == "on")
  * stream       = false
  * temperature  = 0, seed = 42, max_tokens = 512  (only when absent from body)
  * model        = --model (default equals the archived alias, so body is unchanged)
  * n_cache_reuse = N  (only when --cache-reuse N is passed explicitly)

Optional --cold-start sends one tiny uncounted "ping" request first so a
single-slot server's KV state left by an earlier run cannot be reused by
turn 1 of an on-mode replay.

The script never launches or stops a server. Python standard library only.

Output JSON schema (schema = "qwen4-cache-replay/1"):
  meta    : session, mode, base_url, model, cache_reuse, cold_start, started_at, finished_at, wall_s
  turns[] : turn, request_file, status, error, wall_s, timings{prompt_n, cache_n,
            prompt_ms, predicted_n, predicted_ms, predicted_per_second}, finish_reason,
            content_sha256, content_chars, tool_calls_sha256, usage, archived_*,
            matches_archived (content hash), matches_archived_strict (+ tools + finish)
  summary : calls, attempted, ok, errors, skipped, sum_prompt_n, sum_cache_n,
            sum_prompt_ms, sum_predicted_n, sum_predicted_ms, total_wall_s,
            cache_hit_rate, exact_match_content, exact_match_strict, comparable
"""

from __future__ import annotations

import argparse
import copy
import datetime as _dt
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

SCHEMA = "qwen4-cache-replay/1"
DEFAULT_BASE_URL = "http://127.0.0.1:18988/v1"
DEFAULT_MODEL = "qwen4-35b-a3b-ud-q3-k-xl"
# Added only when the recorded request body lacks the field.
ABSENT_DEFAULTS = {"temperature": 0, "seed": 42, "max_tokens": 512}
TIMING_KEYS = ("prompt_n", "cache_n", "prompt_ms", "predicted_n", "predicted_ms",
               "predicted_per_second")
TURN_RE = re.compile(r"^turn-(\d+)$")


def _iso_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_json(obj) -> str:
    blob = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256_text(blob)


def message_extras(message: dict):
    """Return (content, tool_calls) extracted the same way for live + archived."""
    content = message.get("content")
    if content is None:
        content = ""
    if not isinstance(content, str):
        content = json.dumps(content, ensure_ascii=False, sort_keys=True)
    tool_calls = message.get("tool_calls")
    if not tool_calls:
        tool_calls = []
    return content, tool_calls


def list_turns(session_dir: Path):
    turns = []
    for child in session_dir.iterdir():
        if not child.is_dir():
            continue
        m = TURN_RE.match(child.name)
        if m:
            turns.append((int(m.group(1)), child))
    turns.sort(key=lambda pair: pair[0])
    return turns


def load_archived(turn_dir: Path):
    """Read archived response.json if present; never raises."""
    path = turn_dir / "response.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        message = data["choices"][0]["message"]
        content, tool_calls = message_extras(message)
        return {
            "archived_response_present": True,
            "archived_finish_reason": data["choices"][0].get("finish_reason"),
            "archived_content_sha256": sha256_text(content),
            "archived_tool_calls_sha256": sha256_json(tool_calls),
            "archived_content_chars": len(content),
        }
    except Exception as exc:  # corrupt/partial archive: keep going
        return {
            "archived_response_present": True,
            "archived_response_error": f"{type(exc).__name__}: {exc}",
            "archived_finish_reason": None,
            "archived_content_sha256": None,
            "archived_tool_calls_sha256": None,
            "archived_content_chars": None,
        }


def build_payload(original: dict, mode: str, model: str, cache_reuse):
    body = copy.deepcopy(original)
    body["model"] = model
    body["cache_prompt"] = mode == "on"
    body["stream"] = False
    for key, value in ABSENT_DEFAULTS.items():
        if key not in body or body[key] is None:
            body[key] = value
    if cache_reuse is not None:
        # llama.cpp-specific per-request field (min chunk size for KV-shift reuse).
        body["n_cache_reuse"] = int(cache_reuse)
    return body


def post_json(opener, url: str, body: dict, timeout: float):
    """POST JSON. Returns (status, parsed_or_None, raw_text, error_or_None)."""
    payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "qwen4-cache-replay/1",
        },
    )
    status = None
    try:
        with opener.open(req, timeout=timeout) as resp:
            status = getattr(resp, "status", None) or resp.getcode()
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        status = exc.code
        try:
            raw = exc.read().decode("utf-8", errors="replace")
        except Exception:
            raw = ""
        snippet = " ".join(raw.split())[:300]
        return status, None, raw, f"HTTP {exc.code}: {snippet}"
    except urllib.error.URLError as exc:
        return None, None, "", f"URLError: {exc.reason}"
    except (TimeoutError, OSError) as exc:
        return None, None, "", f"{type(exc).__name__}: {exc}"
    try:
        parsed = json.loads(raw)
    except Exception as exc:
        return status, None, raw, f"invalid JSON response: {exc}; body={raw[:200]!r}"
    return status, parsed, raw, None


def extract_timings(parsed: dict):
    src = parsed.get("timings") if isinstance(parsed, dict) else None
    if not isinstance(src, dict):
        return {key: None for key in TIMING_KEYS}
    out = {}
    for key in TIMING_KEYS:
        value = src.get(key)
        out[key] = value if isinstance(value, (int, float)) and not isinstance(value, bool) else None
    return out


def run(args) -> int:
    session_dir = Path(args.session).resolve()
    if not session_dir.is_dir():
        print(f"error: session directory not found: {session_dir}", file=sys.stderr)
        return 2
    turn_dirs = list_turns(session_dir)
    if not turn_dirs:
        print(f"error: no turn-<N> directories under {session_dir}", file=sys.stderr)
        return 2

    base_url = args.base_url.rstrip("/")
    url = f"{base_url}/chat/completions"
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    started_at = _iso_now()
    run_t0 = time.perf_counter()
    records = []
    stopped_early = False

    print(f"session : {session_dir}")
    print(f"mode    : {args.mode} (cache_prompt={str(args.mode == 'on').lower()}) -> {url}")
    print(f"model   : {args.model}   turns: {len(turn_dirs)}   timeout: {args.timeout}s"
          + (f"   n_cache_reuse: {args.cache_reuse}" if args.cache_reuse is not None else ""))

    cold_start = {"requested": bool(args.cold_start)}
    if args.cold_start:
        # Uncounted preflight: replace any leftover slot KV state with an
        # unrelated tiny prompt. Only use with --mode on (off never reuses).
        ping = {
            "model": args.model,
            "messages": [{"role": "user", "content": "ping"}],
            "max_tokens": 1,
            "temperature": 0,
            "seed": 42,
            "stream": False,
            "cache_prompt": True,
        }
        c_status, c_parsed, _raw, c_error = post_json(opener, url, ping, args.timeout)
        cold_start.update({"status": c_status, "error": c_error})
        print(f"[{args.mode}] cold-start preflight: "
              + (f"HTTP {c_status} ok (uncounted)" if c_error is None else f"WARN {c_error}"),
              flush=True)

    for number, turn_dir in turn_dirs:
        label = turn_dir.name
        request_path = turn_dir / "request.json"
        archived = load_archived(turn_dir) or {
            "archived_response_present": False,
            "archived_finish_reason": None,
            "archived_content_sha256": None,
            "archived_tool_calls_sha256": None,
            "archived_content_chars": None,
        }
        record = {
            "turn": number,
            "turn_dir": label,
            "request_file": str(request_path),
            "messages": None,
            "status": None,
            "error": None,
            "wall_s": None,
            "timings": {key: None for key in TIMING_KEYS},
            "finish_reason": None,
            "content_chars": None,
            "content_sha256": None,
            "tool_calls_sha256": None,
            "usage": None,
            "response_id": None,
            "matches_archived": None,
            "matches_archived_strict": None,
            **archived,
        }

        if stopped_early:
            record["error"] = "not run (stopped after earlier error)"
            records.append(record)
            print(f"[{args.mode}] {label}: SKIPPED (stopped earlier)", flush=True)
            continue

        try:
            original = json.loads(request_path.read_text(encoding="utf-8"))
            if not isinstance(original, dict):
                raise ValueError("request.json is not a JSON object")
            record["messages"] = len(original.get("messages") or [])
            body = build_payload(original, args.mode, args.model, args.cache_reuse)
        except Exception as exc:
            record["error"] = f"bad request file: {type(exc).__name__}: {exc}"
            records.append(record)
            print(f"[{args.mode}] {label}: ERROR {record['error']}", flush=True)
            if args.stop_on_error:
                stopped_early = True
            continue

        record["request_bytes"] = len(json.dumps(body, ensure_ascii=False).encode("utf-8"))
        t0 = time.perf_counter()
        status, parsed, raw, error = post_json(opener, url, body, args.timeout)
        wall_s = time.perf_counter() - t0
        record["wall_s"] = round(wall_s, 3)
        record["status"] = status

        if error is not None:
            record["error"] = error
        elif not isinstance(parsed, dict) or not parsed.get("choices"):
            record["error"] = f"response has no choices: {str(parsed)[:200]}"
        else:
            choice = parsed["choices"][0]
            message = choice.get("message") or {}
            content, tool_calls = message_extras(message)
            timings = extract_timings(parsed)
            usage = parsed.get("usage") if isinstance(parsed.get("usage"), dict) else {}
            record.update({
                "finish_reason": choice.get("finish_reason"),
                "timings": timings,
                "content_chars": len(content),
                "content_sha256": sha256_text(content),
                "tool_calls_sha256": sha256_json(tool_calls),
                "response_id": parsed.get("id"),
                "usage": {
                    "prompt_tokens": usage.get("prompt_tokens"),
                    "completion_tokens": usage.get("completion_tokens"),
                    "cached_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
                    if isinstance(usage.get("prompt_tokens_details"), dict) else None,
                },
            })
            if record["archived_content_sha256"] is not None:
                record["matches_archived"] = (
                    record["content_sha256"] == record["archived_content_sha256"])
                record["matches_archived_strict"] = (
                    record["matches_archived"]
                    and record["tool_calls_sha256"] == record["archived_tool_calls_sha256"]
                    and record["finish_reason"] == record["archived_finish_reason"])

        records.append(record)
        timings = record["timings"]
        if record["error"]:
            print(f"[{args.mode}] {label}: ERROR after {record['wall_s']}s: {record['error']}",
                  flush=True)
            if args.stop_on_error:
                stopped_early = True
        else:
            print(
                f"[{args.mode}] {label}: HTTP {record['status']} wall={record['wall_s']:.2f}s "
                f"prompt_n={timings['prompt_n']} cache_n={timings['cache_n']} "
                f"prompt_ms={timings['prompt_ms']} predicted_n={timings['predicted_n']} "
                f"finish={record['finish_reason']} content_sha256={record['content_sha256'][:12]} "
                f"archived_match={record['matches_archived']}",
                flush=True,
            )

    total_wall = round(time.perf_counter() - run_t0, 3)

    def _sum(key, sub=None):
        values = []
        for rec in records:
            value = rec[key] if sub is None else rec[sub][key]
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                values.append(value)
        return sum(values)

    ok_records = [r for r in records if not r["error"]]
    comparable = [r for r in records if r["matches_archived"] is not None]
    sum_prompt_n = _sum("prompt_n", "timings")
    sum_cache_n = _sum("cache_n", "timings")
    seen_tokens = sum_prompt_n + sum_cache_n
    summary = {
        "calls": len(records),
        "attempted": sum(1 for r in records if r["wall_s"] is not None),
        "ok": len(ok_records),
        "errors": sum(1 for r in records if r["error"] and r["wall_s"] is not None),
        "skipped": sum(1 for r in records if r["wall_s"] is None and r["error"]),
        "sum_prompt_n": sum_prompt_n,
        "sum_cache_n": sum_cache_n,
        "sum_prompt_ms": round(_sum("prompt_ms", "timings"), 3),
        "sum_predicted_n": _sum("predicted_n", "timings"),
        "sum_predicted_ms": round(_sum("predicted_ms", "timings"), 3),
        "total_wall_s": total_wall,
        "cache_hit_rate": round(sum_cache_n / seen_tokens, 4) if seen_tokens else None,
        "comparable": len(comparable),
        "exact_match_content": sum(1 for r in comparable if r["matches_archived"]),
        "exact_match_strict": sum(1 for r in comparable if r["matches_archived_strict"]),
    }
    result = {
        "schema": SCHEMA,
        "meta": {
            "session": str(session_dir),
            "session_name": f"{session_dir.parent.name}/{session_dir.name}",
            "mode": args.mode,
            "cache_prompt": args.mode == "on",
            "cache_reuse": args.cache_reuse,
            "base_url": base_url,
            "model": args.model,
            "timeout_s": args.timeout,
            "stop_on_error": args.stop_on_error,
            "cold_start": cold_start,
            "started_at": started_at,
            "finished_at": _iso_now(),
            "wall_s": total_wall,
        },
        "turns": records,
        "summary": summary,
    }
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("-" * 72)
    print(f"SUMMARY mode={args.mode} session={result['meta']['session_name']}")
    print(f"  calls={summary['calls']} ok={summary['ok']} errors={summary['errors']} "
          f"skipped={summary['skipped']}")
    print(f"  sum prompt_n (uncached processed tokens) = {summary['sum_prompt_n']}")
    print(f"  sum cache_n  (reused cached tokens)      = {summary['sum_cache_n']}")
    print(f"  sum prompt_ms                            = {summary['sum_prompt_ms']:.3f}"
          f"  ({summary['sum_prompt_ms'] / 1000.0:.3f} s)")
    print(f"  sum predicted_n                          = {summary['sum_predicted_n']}"
          f"  sum predicted_ms = {summary['sum_predicted_ms']:.3f}")
    print(f"  cache hit rate (cache_n / prompt+cache)  = {summary['cache_hit_rate']}")
    print(f"  total wall (client, all calls)           = {summary['total_wall_s']:.3f} s")
    print(f"  exact-match content hash                 = {summary['exact_match_content']}"
          f" / {summary['comparable']} comparable")
    print(f"  exact-match content+tools+finish         = {summary['exact_match_strict']}"
          f" / {summary['comparable']} comparable")
    print(f"  wrote {out_path}")
    return 0 if summary["errors"] == 0 and summary["skipped"] == 0 else 1


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Replay archived llama.cpp agent requests with cache_prompt off/on "
                    "(never starts a server).")
    parser.add_argument("--session", required=True,
                        help="session build directory containing turn-*/request.json")
    parser.add_argument("--mode", required=True, choices=["off", "on"],
                        help="off -> cache_prompt=false, on -> cache_prompt=true")
    parser.add_argument("--out", required=True, help="output JSON path")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL,
                        help=f"OpenAI-compatible base URL (default {DEFAULT_BASE_URL})")
    parser.add_argument("--model", default=DEFAULT_MODEL,
                        help=f"model alias sent in the body (default {DEFAULT_MODEL})")
    parser.add_argument("--cache-reuse", type=int, default=None, metavar="N",
                        help="optional: inject per-request llama.cpp field n_cache_reuse=N "
                             "(KV-shift chunk reuse, only meaningful with --mode on)")
    parser.add_argument("--timeout", type=float, default=1800.0,
                        help="per-request HTTP timeout in seconds (default 1800)")
    parser.add_argument("--stop-on-error", action="store_true",
                        help="stop the loop after the first failed call (default: continue)")
    parser.add_argument("--cold-start", action="store_true",
                        help="send one tiny uncounted request first so leftover KV state on a "
                             "single-slot server cannot be reused by turn 1 (use with --mode on)")
    return parser.parse_args(argv)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    args = parse_args(argv)
    try:
        return run(args)
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
