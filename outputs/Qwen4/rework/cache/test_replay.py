#!/usr/bin/env python3
"""End-to-end test of replay_cache.py against mock_server.py (stdlib only).

Starts a tiny mock OpenAI-compatible server on 127.0.0.1:18999 (never 18988,
no GPU, no model), replays a synthetic 4-turn session plus the archived
workorder-repair/Pi session against it, checks the output JSON schema and
arithmetic, checks defaults injection and cache_prompt toggling via the mock
request log, and exercises connection-error / HTTP-error / --stop-on-error paths.

Artifacts are kept under ./mock_test/ as evidence.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
QWEN4 = HERE.parents[1]            # .../outputs/Qwen4
OUT = HERE / "mock_test"
PORT = 18999
DEAD_PORT = 18998
BASE = f"http://127.0.0.1:{PORT}/v1"
REAL_SESSION = QWEN4 / "workorder-repair" / "build" / "Pi"
MODEL = "qwen4-35b-a3b-ud-q3-k-xl"
MOCK_CONTENT = "mock content"

CHECKS = []


def check(cond, message):
    if not cond:
        raise AssertionError(message)
    CHECKS.append(message)
    print(f"  ok: {message}")


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def archived_response(content=MOCK_CONTENT, finish="stop"):
    return {
        "choices": [{"index": 0, "finish_reason": finish,
                     "message": {"role": "assistant", "content": content}}],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
    }


def build_synth_session():
    root = OUT / "synth_session"
    if root.exists():
        shutil.rmtree(root)
    sys_msg = {"role": "system", "content": "You are a test agent. " + "S" * 400}
    user_msg = {"role": "user", "content": "Fix the bug. " + "U" * 600}
    tools = [{"type": "function",
              "function": {"name": "bash", "description": "run", "parameters": {"type": "object"}}}]
    t1 = [sys_msg, user_msg]
    t2 = t1 + [{"role": "assistant", "content": "", "tool_calls": [
        {"id": "call_a", "type": "function",
         "function": {"name": "bash", "arguments": "{\"command\":\"ls\"}"}}]},
        {"role": "tool", "tool_call_id": "call_a", "content": "app.js\nindex.html " + "R" * 500}]
    t3 = t2 + [{"role": "assistant", "content": "", "tool_calls": [
        {"id": "call_b", "type": "function",
         "function": {"name": "bash", "arguments": "{\"command\":\"cat app.js\"}"}}]},
        {"role": "tool", "tool_call_id": "call_b", "content": "code " + "C" * 1500}]
    t4 = t3 + [{"role": "assistant", "content": "", "tool_calls": [
        {"id": "call_c", "type": "function",
         "function": {"name": "bash", "arguments": "{\"command\":\"echo done\"}"}}]},
        {"role": "tool", "tool_call_id": "call_c", "content": "done"}]

    # turn-01 deliberately lacks temperature/seed/max_tokens/stream: replay must inject defaults.
    write_json(root / "turn-01" / "request.json", {
        "model": MODEL, "messages": t1, "tools": tools, "cache_prompt": False,
        "chat_template_kwargs": {"enable_thinking": False}})
    write_json(root / "turn-01" / "response.json", archived_response())
    # turn-02 has explicit sampling values that must be preserved, not overwritten.
    write_json(root / "turn-02" / "request.json", {
        "model": MODEL, "messages": t2, "tools": tools, "cache_prompt": False,
        "temperature": 0.0, "seed": 42, "max_tokens": 100, "stream": False})
    write_json(root / "turn-02" / "response.json", archived_response())
    write_json(root / "turn-03" / "request.json", {
        "model": MODEL, "messages": t3, "tools": tools, "cache_prompt": False,
        "temperature": 0, "seed": 42, "max_tokens": 77, "stream": False})
    write_json(root / "turn-03" / "response.json", archived_response())
    # turn-04 has request.json but no response.json (archived response missing).
    write_json(root / "turn-04" / "request.json", {
        "model": MODEL, "messages": t4, "tools": tools, "cache_prompt": False,
        "temperature": 0, "seed": 42, "max_tokens": 77, "stream": False})
    return root


TOP_KEYS = {"schema", "meta", "turns", "summary"}
META_KEYS = {"session", "session_name", "mode", "cache_prompt", "cache_reuse", "cold_start",
             "base_url", "model", "timeout_s", "stop_on_error", "started_at", "finished_at",
             "wall_s"}
TURN_KEYS = {"turn", "turn_dir", "request_file", "messages", "status", "error", "wall_s",
             "timings", "finish_reason", "content_chars", "content_sha256",
             "tool_calls_sha256", "usage", "response_id", "matches_archived",
             "matches_archived_strict", "archived_response_present",
             "archived_finish_reason", "archived_content_sha256",
             "archived_tool_calls_sha256"}
TIMING_KEYS = {"prompt_n", "cache_n", "prompt_ms", "predicted_n", "predicted_ms",
               "predicted_per_second"}
SUMMARY_KEYS = {"calls", "attempted", "ok", "errors", "skipped", "sum_prompt_n",
                "sum_cache_n", "sum_prompt_ms", "sum_predicted_n", "sum_predicted_ms",
                "total_wall_s", "cache_hit_rate", "comparable", "exact_match_content",
                "exact_match_strict"}


def validate_schema(data, expected_mode, expected_turns):
    check(data.get("schema") == "qwen4-cache-replay/1", "schema id is qwen4-cache-replay/1")
    check(TOP_KEYS <= set(data), "top-level keys present")
    check(META_KEYS <= set(data["meta"]), "meta keys present")
    check(data["meta"]["mode"] == expected_mode, f"meta.mode == {expected_mode}")
    check(data["meta"]["cache_prompt"] is (expected_mode == "on"), "meta.cache_prompt matches mode")
    turns = data["turns"]
    summary = data["summary"]
    check(SUMMARY_KEYS <= set(summary), "summary keys present")
    check(len(turns) == expected_turns, f"{expected_turns} turn records written")
    check([t["turn"] for t in turns] == list(range(1, expected_turns + 1)),
          "turns sorted numerically 1..N")
    for t in turns:
        assert TURN_KEYS <= set(t), f"turn {t['turn']} missing keys {TURN_KEYS - set(t)}"
        assert TIMING_KEYS == set(t["timings"]), f"turn {t['turn']} timing keys"
    check(True, "every turn record has all required keys and timing keys")
    ok_turns = [t for t in turns if not t["error"]]
    check(summary["calls"] == expected_turns, "summary.calls == turn count")
    check(summary["ok"] == len(ok_turns), "summary.ok == turns without error")
    check(summary["errors"] == sum(1 for t in turns if t["error"] and t["wall_s"] is not None),
          "summary.errors == attempted turns with error")
    check(summary["skipped"] == sum(1 for t in turns if t["wall_s"] is None and t["error"]),
          "summary.skipped == unattempted turns")
    check(summary["attempted"] == summary["ok"] + summary["errors"],
          "summary.attempted == ok + errors")
    check(summary["sum_prompt_n"] == sum(t["timings"]["prompt_n"] or 0 for t in turns),
          "summary.sum_prompt_n == sum of per-turn prompt_n")
    check(summary["sum_cache_n"] == sum(t["timings"]["cache_n"] or 0 for t in turns),
          "summary.sum_cache_n == sum of per-turn cache_n")
    check(abs(summary["sum_prompt_ms"]
              - sum(t["timings"]["prompt_ms"] or 0 for t in turns)) < 0.01,
          "summary.sum_prompt_ms == sum of per-turn prompt_ms")
    check(abs(summary["total_wall_s"]
              - sum(t["wall_s"] or 0 for t in turns)) < 1.5,
          "summary.total_wall_s ~= sum of per-turn wall_s")
    comparable = [t for t in turns if t["matches_archived"] is not None]
    check(summary["comparable"] == len(comparable), "summary.comparable count")
    check(summary["exact_match_content"] == sum(1 for t in comparable if t["matches_archived"]),
          "summary.exact_match_content count")
    check(summary["exact_match_strict"]
          == sum(1 for t in comparable if t["matches_archived_strict"]),
          "summary.exact_match_strict count")
    for t in ok_turns:
        assert t["status"] == 200 and t["finish_reason"] and len(t["content_sha256"]) == 64
        for key in ("prompt_n", "cache_n", "prompt_ms", "predicted_n", "predicted_ms",
                    "predicted_per_second"):
            assert isinstance(t["timings"][key], (int, float)), f"turn {t['turn']} timing {key}"


def run_replay(name, session, mode, out_dir, base_url=BASE, extra=()):
    out = out_dir / f"{name}.json"
    cmd = [sys.executable, "-B", str(HERE / "replay_cache.py"),
           "--session", str(session), "--mode", mode, "--out", str(out),
           "--base-url", base_url, "--model", MODEL, *extra]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=120)
    (out_dir / f"{name}.stdout.txt").write_text(proc.stdout + "\n--- stderr ---\n" + proc.stderr,
                                                encoding="utf-8")
    print(f"  ran replay {name}: exit={proc.returncode}")
    return proc, out


def load_log(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    synth = build_synth_session()
    mock_log = OUT / "mock-requests.jsonl"

    server = subprocess.Popen(
        [sys.executable, "-B", str(HERE / "mock_server.py"), "--port", str(PORT),
         "--log", str(mock_log)],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
        errors="replace")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        ready = False
        for _ in range(100):
            try:
                with opener.open(f"http://127.0.0.1:{PORT}/health", timeout=1) as resp:
                    if resp.status == 200:
                        ready = True
                        break
            except Exception:
                time.sleep(0.1)
        if not ready:
            raise RuntimeError("mock server did not start on 127.0.0.1:%d" % PORT)
        print(f"mock server ready on 127.0.0.1:{PORT}; replaying...")

        # ---- 1. synthetic session, mode on (cold), then off ----
        print("\n[1] synthetic 4-turn session, mode on (cold cache, with --cold-start preflight)")
        proc, out_on = run_replay("synth-on", synth, "on", OUT, extra=("--cold-start",))
        check(proc.returncode == 0, "synth on: exit code 0")
        synth_on = json.loads(out_on.read_text(encoding="utf-8"))
        validate_schema(synth_on, "on", 4)
        check(synth_on["summary"]["errors"] == 0 and synth_on["summary"]["skipped"] == 0,
              "synth on: 0 errors, 0 skipped")
        check(synth_on["meta"]["cold_start"].get("requested") is True
              and synth_on["meta"]["cold_start"].get("status") == 200,
              "synth on: uncounted cold-start preflight sent and acknowledged")
        check(synth_on["turns"][0]["timings"]["cache_n"] == 0, "synth on: turn 1 is cold (cache_n=0)")
        check(synth_on["summary"]["sum_cache_n"] > 0, "synth on: later turns reuse cache (sum cache_n>0)")
        check(synth_on["summary"]["exact_match_content"] == 3,
              "synth on: 3/3 archived responses match content hash")
        check(synth_on["summary"]["exact_match_strict"] == 3, "synth on: 3/3 strict matches")
        check(synth_on["summary"]["comparable"] == 3, "synth on: 3 comparable, turn 4 uncomparable")
        check(synth_on["turns"][3]["matches_archived"] is None
              and synth_on["turns"][3]["archived_response_present"] is False,
              "synth on: missing archived response.json -> matches_archived null")

        print("\n[2] synthetic session, mode off")
        proc, out_off = run_replay("synth-off", synth, "off", OUT)
        check(proc.returncode == 0, "synth off: exit code 0")
        synth_off = json.loads(out_off.read_text(encoding="utf-8"))
        validate_schema(synth_off, "off", 4)
        check(synth_off["summary"]["sum_cache_n"] == 0, "synth off: cache_n is 0 on every turn")
        check(all(t["timings"]["cache_n"] == 0 for t in synth_off["turns"]), "synth off: all cache_n 0")
        check(synth_off["summary"]["exact_match_content"] == 3, "synth off: 3/3 content matches")
        check(synth_on["summary"]["sum_prompt_n"] < synth_off["summary"]["sum_prompt_n"],
              "synth on: fewer uncached prompt tokens than off")
        check(synth_on["summary"]["sum_prompt_n"] + synth_on["summary"]["sum_cache_n"]
              == synth_off["summary"]["sum_prompt_n"] + synth_off["summary"]["sum_cache_n"],
              "synth: total prompt tokens (prompt_n+cache_n) equal on/off")

        # ---- verify request bodies seen by mock ----
        log = load_log(mock_log)
        check(len(log) == 9, "mock received 9 requests: 1 preflight + 4 on + 4 off")
        check(log[0]["body"]["max_tokens"] == 1 and len(log[0]["body"]["messages"]) == 1,
              "request 0: cold-start preflight is a tiny unrelated 1-message request")
        first = log[1]["body"]
        src1 = json.loads((synth / "turn-01" / "request.json").read_text(encoding="utf-8"))
        check(first["cache_prompt"] is True and first["stream"] is False,
              "turn-01: cache_prompt=true, stream=false injected")
        check(first["temperature"] == 0 and first["seed"] == 42 and first["max_tokens"] == 512,
              "turn-01: absent temperature/seed/max_tokens filled with 0/42/512")
        check(first["messages"] == src1["messages"] and first["tools"] == src1["tools"]
              and first["chat_template_kwargs"] == src1["chat_template_kwargs"],
              "turn-01: messages/tools/chat_template_kwargs forwarded as-is")
        check(log[2]["body"]["max_tokens"] == 100 and log[2]["body"]["temperature"] == 0.0,
              "turn-02: existing max_tokens/temperature preserved")
        check(all(entry["body"]["cache_prompt"] is False for entry in log[5:9]),
              "mode-off turns: cache_prompt=false")

        # ---- 3. archived workorder-repair/Pi session through the mock ----
        print("\n[3] archived workorder-repair/Pi session against mock (off, then on)")
        proc, real_off_path = run_replay("repair-Pi-off.mock", REAL_SESSION, "off", OUT)
        check(proc.returncode == 0, "repair-Pi mock off: exit code 0")
        real_off = json.loads(real_off_path.read_text(encoding="utf-8"))
        validate_schema(real_off, "off", 4)
        check(real_off["summary"]["sum_cache_n"] == 0, "repair-Pi mock off: sum cache_n == 0")
        check(real_off["summary"]["exact_match_content"] == 0
              and real_off["summary"]["comparable"] == 4,
              "repair-Pi mock off: 0/4 content matches (mock text != archived), 4 comparable")

        proc, real_on_path = run_replay("repair-Pi-on.mock", REAL_SESSION, "on", OUT)
        check(proc.returncode == 0, "repair-Pi mock on: exit code 0")
        real_on = json.loads(real_on_path.read_text(encoding="utf-8"))
        validate_schema(real_on, "on", 4)
        check(real_on["summary"]["sum_cache_n"] > 0, "repair-Pi mock on: sum cache_n > 0")
        check(real_on["summary"]["sum_prompt_n"] < real_off["summary"]["sum_prompt_n"],
              "repair-Pi mock on: fewer uncached prompt tokens than off")
        check(real_on["summary"]["sum_prompt_n"] + real_on["summary"]["sum_cache_n"]
              == real_off["summary"]["sum_prompt_n"] + real_off["summary"]["sum_cache_n"],
              "repair-Pi mock: total prompt tokens equal on/off")
        log2 = load_log(mock_log)
        check(len(log2) == 17, "mock received 17 requests total (1 preflight + 16 turns)")
        check([e["body"]["cache_prompt"] for e in log2[9:13]] == [False] * 4
              and [e["body"]["cache_prompt"] for e in log2[13:17]] == [True] * 4,
              "repair-Pi mock: cache_prompt toggled false/true for the two runs")
        check(all(e["body"]["stream"] is False for e in log2), "all 17 requests sent stream=false")

        # ---- 4. error handling: dead port ----
        print("\n[4] error handling (dead port, continue vs --stop-on-error)")
        dead = f"http://127.0.0.1:{DEAD_PORT}/v1"
        proc, dead_path = run_replay("deadport-continue", synth, "on", OUT, base_url=dead,
                                     extra=("--timeout", "3"))
        check(proc.returncode == 1, "dead port: exit code 1")
        dead_data = json.loads(dead_path.read_text(encoding="utf-8"))
        validate_schema(dead_data, "on", 4)
        check(dead_data["summary"]["errors"] == 4 and dead_data["summary"]["skipped"] == 0,
              "dead port: all 4 turns attempted and errored, loop continued")
        check(all(t["error"] and t["status"] is None for t in dead_data["turns"]),
              "dead port: per-turn error recorded, status null")

        proc, stop_path = run_replay("deadport-stop", synth, "on", OUT, base_url=dead,
                                     extra=("--timeout", "3", "--stop-on-error"))
        check(proc.returncode == 1, "dead port --stop-on-error: exit code 1")
        stop_data = json.loads(stop_path.read_text(encoding="utf-8"))
        validate_schema(stop_data, "on", 4)
        check(stop_data["summary"]["attempted"] == 1 and stop_data["summary"]["skipped"] == 3,
              "dead port --stop-on-error: stops after first error (1 attempted, 3 skipped)")

        # ---- 5. error handling: HTTP 404 from mock ----
        print("\n[5] HTTP error handling (404 path on mock)")
        proc, http_path = run_replay("http404", synth, "off", OUT, base_url=BASE + "/wrong")
        check(proc.returncode == 1, "HTTP 404: exit code 1")
        http_data = json.loads(http_path.read_text(encoding="utf-8"))
        validate_schema(http_data, "off", 4)
        check(http_data["summary"]["errors"] == 4
              and all("HTTP 404" in (t["error"] or "") and t["status"] == 404
                      for t in http_data["turns"]),
              "HTTP 404: status + error captured for every turn, continued")

        print(f"\nPASS: {len(CHECKS)} checks passed")
        print(f"artifacts: {OUT}")
        return 0
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
        if server.stdout:
            mock_stdout = server.stdout.read()
            (OUT / "mock-server.log").write_text(mock_stdout, encoding="utf-8")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
