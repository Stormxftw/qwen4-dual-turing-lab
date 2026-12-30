#!/usr/bin/env python3
"""Expected prompt-cache behaviour for archived Qwen4 autonomous-agent sessions.

Reads only the archived files (request.json, response.json, ledger.csv,
comparison.csv, summaries.csv) and reports, per candidate session:

  * number of calls, archived prompt tokens (cumulative input), generated tokens,
    prompt-processing seconds (ledger.csv prefill_ms when available, else
    response.json timings.prompt_ms), decode seconds, wall seconds
  * how much of each request is an exact prefix of the previous request's
    message list (message-level, canonical JSON)
  * an estimate of what cache_prompt=true would reuse: after a fully-prefixed
    turn the KV cache holds the previous prompt plus its generated tokens, so
    cached_n ~= min(prompt_n, prev_prompt_n + prev_predicted_n - 1); after a
    compaction/summary reset it holds nothing useful (cached_n ~= 0)
  * a rough linear estimate of prompt-processing time saved

Also picks the two sessions to demo (best short 3-4 call chain, best long chain).
Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

CANDIDATE_GLOBS = ("workorder-*/build/*",)


def canon(message) -> str:
    return json.dumps(message, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv_rows(path: Path):
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def to_int(value):
    try:
        return int(str(value).strip())
    except Exception:
        return None


def to_float(value):
    try:
        return float(str(value).strip())
    except Exception:
        return None


def find_comparison_row(session_dir: Path, calls: int, tokens_in: int):
    """Match a row in workorder-*/comparison.csv by arm name, turns and input."""
    workorder = session_dir.parents[1]
    for row in read_csv_rows(workorder / "comparison.csv"):
        if (row.get("arm") == session_dir.name
                and to_int(row.get("turns")) == calls
                and to_int(row.get("input")) == tokens_in):
            return row
    return None


def analyse_session(session_dir: Path):
    turn_dirs = []
    for child in session_dir.iterdir():
        if child.is_dir() and child.name.startswith("turn-"):
            try:
                number = int(child.name.split("-", 1)[1])
            except ValueError:
                continue
            if (child / "request.json").is_file():
                turn_dirs.append((number, child))
    turn_dirs.sort(key=lambda pair: pair[0])

    ledger = {}
    for row in read_csv_rows(session_dir / "ledger.csv"):
        num = to_int(row.get("turn"))
        if num is not None:
            ledger[num] = row

    turns = []
    prev_msgs = None
    prev_canon = None
    prev_seen = None  # values from the immediately preceding *completed* turn
    prefill_from_ledger = True

    for number, turn_dir in turn_dirs:
        request = read_json(turn_dir / "request.json")
        msgs = request.get("messages") or []
        msgs_canon = [canon(m) for m in msgs]
        cur_chars = sum(len(c) for c in msgs_canon)

        row = ledger.get(number)
        resp_path = turn_dir / "response.json"
        resp = read_json(resp_path) if resp_path.is_file() else None
        timings = (resp or {}).get("timings") or {}
        choice = ((resp or {}).get("choices") or [None])[0] or {}
        finish = choice.get("finish_reason")

        response_prompt_n = timings.get("prompt_n")
        response_prompt_ms = timings.get("prompt_ms")
        response_pred_n = timings.get("predicted_n")
        response_pred_ms = timings.get("predicted_ms")

        ledger_input = to_int(row.get("input")) if row else None
        ledger_output = to_int(row.get("output")) if row else None
        ledger_prefill_ms = to_float(row.get("prefill_ms")) if row else None
        ledger_decode_ms = to_float(row.get("decode_ms")) if row else None

        prompt_n = response_prompt_n if response_prompt_n is not None else ledger_input
        prompt_ms = ledger_prefill_ms if ledger_prefill_ms is not None else response_prompt_ms
        if ledger_prefill_ms is None and response_prompt_ms is not None:
            prefill_from_ledger = False
        predicted_n = response_pred_n if response_pred_n is not None else ledger_output
        predicted_ms = ledger_decode_ms if ledger_decode_ms is not None else response_pred_ms

        completed = resp is not None
        tools = (row.get("tools") or "").strip() if row else None

        entry = {
            "turn": number,
            "completed": completed,
            "messages": len(msgs),
            "prompt_n": prompt_n,
            "cache_n_archived": timings.get("cache_n"),
            "prompt_ms": prompt_ms,
            "predicted_n": predicted_n,
            "predicted_ms": predicted_ms,
            "finish_reason": finish,
            "tools": tools,
            "ledger_input": ledger_input,
            "ledger_prefill_ms": ledger_prefill_ms,
            "ledger_matches_response": (
                None if (ledger_input is None or response_prompt_n is None)
                else ledger_input == response_prompt_n
                and (ledger_prefill_ms is None or response_prompt_ms is None
                     or abs(ledger_prefill_ms - response_prompt_ms) < 0.01)),
        }

        # --- prefix relationship to the previous request's message list ---
        if prev_msgs is None:
            common_msgs = 0
            common_chars_prev = 0
            common_chars_cur = 0
            prefix_kind = "first"
        else:
            common_msgs = 0
            while (common_msgs < min(len(prev_msgs), len(msgs))
                   and prev_canon[common_msgs] == msgs_canon[common_msgs]):
                common_msgs += 1
            common_chars_prev = sum(len(c) for c in prev_canon[:common_msgs])
            common_chars_cur = sum(len(c) for c in msgs_canon[:common_msgs])
            if common_msgs == len(prev_msgs) and len(prev_msgs) > 0:
                prefix_kind = "continuation"
            elif common_msgs == 0:
                prefix_kind = "reset"
            else:
                prefix_kind = "partial"

        prev_chars = sum(len(c) for c in prev_canon) if prev_canon else 0
        char_frac_prev = (common_chars_prev / prev_chars) if prev_chars else 0.0
        char_frac_cur = (common_chars_cur / cur_chars) if cur_chars else 0.0

        # Summary / compaction call: stops without tools on a fresh message list.
        if completed and finish == "stop" and prefix_kind != "continuation":
            if tools is not None:
                is_summary = tools == ""
            else:
                is_summary = len(msgs) == 2
        else:
            is_summary = False

        # An interrupted summarisation call has a request but no response; the
        # system prompt names it ("context summarization assistant") and no tools.
        aborted_summary = (
            not completed
            and not request.get("tools")
            and any("summarization" in str(m.get("content") or "").lower()
                    for m in msgs if m.get("role") == "system")
        )

        entry.update({
            "prev_messages": None if prev_msgs is None else len(prev_msgs),
            "common_prefix_messages": common_msgs,
            "full_prev_prefix": prefix_kind == "continuation",
            "prefix_kind": prefix_kind,
            "prev_chars": prev_chars,
            "current_chars": cur_chars,
            "common_chars_of_prev": common_chars_prev,
            "common_chars_of_current": common_chars_cur,
            "prefix_char_fraction_of_prev": round(char_frac_prev, 4),
            "prefix_char_fraction_of_current": round(char_frac_cur, 4),
            "is_summary": is_summary,
            "aborted_summary": aborted_summary,
        })

        # --- expected cache reuse with cache_prompt=true ---
        cached_est = 0
        if not completed or prompt_n is None:
            cached_est = None
            basis = "incomplete"
        elif prefix_kind == "first":
            cached_est = 0
            basis = "cold start (first request)"
        elif prefix_kind == "continuation" and prev_seen is not None:
            prefill_tokens = (prev_seen["prompt_n"] or 0) + (prev_seen["predicted_n"] or 0) - 1
            cached_est = max(0, min(prompt_n, prefill_tokens))
            basis = "prev prompt_n + prev predicted_n - 1"
        elif prefix_kind == "partial":
            cached_est = int(round(prompt_n * char_frac_cur))
            basis = "char-share of common message prefix"
        else:
            cached_est = 0
            basis = "no shared message prefix (reset/summary/rebuild)"

        processed_est = None if cached_est is None else max(0, prompt_n - cached_est)
        saved_ms_est = None
        if (cached_est is not None and prompt_n and prompt_ms is not None):
            saved_ms_est = prompt_ms * (cached_est / prompt_n)
        entry.update({
            "expected_cached_tokens_on": cached_est,
            "expected_processed_tokens_on": processed_est,
            "expected_basis": basis,
            "expected_prompt_ms_saved_linear": (
                None if saved_ms_est is None else round(saved_ms_est, 3)),
        })
        turns.append(entry)

        if completed:
            prev_seen = entry
        prev_msgs = msgs
        prev_canon = msgs_canon

    completed_turns = [t for t in turns if t["completed"]]
    calls = len(completed_turns)

    def total(key, subset=completed_turns):
        values = [t[key] for t in subset if isinstance(t[key], (int, float))]
        return sum(values)

    tokens_in = total("prompt_n")
    tokens_out = total("predicted_n")
    prefill_ms = total("prompt_ms")
    decode_ms = total("predicted_ms")
    est_cached = total("expected_cached_tokens_on")
    est_processed = total("expected_processed_tokens_on")
    est_saved_ms = total("expected_prompt_ms_saved_linear")

    comparison = find_comparison_row(session_dir, calls, tokens_in) if calls else None
    archive_wall_s = to_float(comparison.get("wall")) if comparison else None

    totals = {
        "turns_listed": len(turns),
        "calls": calls,
        "summary_calls": sum(1 for t in completed_turns if t["is_summary"]),
        "summary_turns": [t["turn"] for t in completed_turns if t["is_summary"]],
        "aborted_summary_calls": sum(1 for t in turns if t["aborted_summary"]),
        "continuation_turns": sum(1 for t in completed_turns if t["prefix_kind"] == "continuation"),
        "reset_turns": sum(1 for t in completed_turns if t["prefix_kind"] == "reset"),
        "partial_turns": sum(1 for t in completed_turns if t["prefix_kind"] == "partial"),
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "prefill_ms": round(prefill_ms, 3),
        "prefill_s": round(prefill_ms / 1000.0, 3),
        "decode_ms": round(decode_ms, 3),
        "decode_s": round(decode_ms / 1000.0, 3),
        "inference_s": round((prefill_ms + decode_ms) / 1000.0, 3),
        "archive_wall_s": archive_wall_s,
        "prefill_source": "ledger.csv" if (ledger and prefill_from_ledger) else "response.json timings",
        "expected_cached_tokens_on": est_cached,
        "expected_processed_tokens_on": est_processed,
        "expected_hit_rate_on": round(est_cached / tokens_in, 4) if tokens_in else None,
        "expected_prefill_saved_s_linear": round(est_saved_ms / 1000.0, 3),
        "expected_prefill_s_on_linear": round((prefill_ms - est_saved_ms) / 1000.0, 3),
        "archive_totals_match_ledger": all(
            t["ledger_matches_response"] in (True, None) for t in completed_turns)
        and bool(ledger),
    }

    return {
        "session": str(session_dir),
        "name": f"{session_dir.parents[1].name}/{session_dir.name}",
        "workorder": session_dir.parents[1].name,
        "harness": session_dir.name,
        "totals": totals,
        "turns": turns,
    }


def discover(root: Path):
    found = []
    for pattern in CANDIDATE_GLOBS:
        for session_dir in sorted(root.glob(pattern)):
            if session_dir.is_dir() and any(session_dir.glob("turn-*/request.json")):
                found.append(session_dir)
    return found


def pick_demos(sessions):
    short_pool = [
        s for s in sessions
        if 3 <= s["totals"]["calls"] <= 4
        and s["totals"]["summary_calls"] == 0
        and s["totals"]["continuation_turns"] == s["totals"]["calls"] - 1
    ]
    long_pool = [
        s for s in sessions
        if s["totals"]["calls"] >= 8 and s["totals"]["summary_calls"] >= 1
    ]
    short = max(short_pool, key=lambda s: (s["totals"]["calls"], s["totals"]["tokens_in"]),
                default=None)
    long = max(long_pool, key=lambda s: (s["totals"]["calls"], s["totals"]["tokens_in"]),
               default=None)
    return short, long


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        out.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(out)


def fmt_num(value, digits=3):
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:,.{digits}f}"
    return f"{value:,}"


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    default_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Expected prompt-cache behaviour from archived ledgers/requests.")
    parser.add_argument("--root", default=str(default_root),
                        help="Qwen4 outputs directory (default: repo outputs/Qwen4)")
    parser.add_argument("--session", action="append", default=None,
                        help="explicit session build dir (repeatable); default: auto-discover")
    parser.add_argument("--json", default=None, help="write full analysis JSON here")
    parser.add_argument("--detail", action="store_true", help="print per-turn prefix table")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    if args.session:
        dirs = [Path(p).resolve() for p in args.session]
    else:
        dirs = discover(root)
    if not dirs:
        print(f"no candidate sessions found under {root}", file=sys.stderr)
        return 2

    sessions = [analyse_session(d) for d in dirs]

    print("## Archived totals\n")
    rows = []
    for s in sessions:
        t = s["totals"]
        calls_cell = f"{t['calls']}" + (f" (+{t['turns_listed'] - t['calls']} aborted)"
                                        if t["turns_listed"] > t["calls"] else "")
        summary_cell = f"{t['summary_calls']}" + (
            f" (+{t['aborted_summary_calls']} aborted)" if t["aborted_summary_calls"] else "")
        rows.append([
            s["name"], calls_cell, summary_cell,
            fmt_num(t["tokens_in"]), fmt_num(t["tokens_out"]),
            fmt_num(t["prefill_s"]), fmt_num(t["decode_s"]),
            fmt_num(t["inference_s"]), fmt_num(t["archive_wall_s"]),
        ])
    print(md_table(["Session", "Calls", "Summary calls", "Input tok", "Output tok",
                    "Prefill s", "Decode s", "Infer s", "Wall s"], rows))

    print("\n## Prefix structure and expected cache_prompt=true behaviour (estimates)\n")
    rows = []
    for s in sessions:
        t = s["totals"]
        hit = "-" if t["expected_hit_rate_on"] is None else f"{t['expected_hit_rate_on'] * 100:.1f}%"
        rows.append([
            s["name"],
            f"{t['continuation_turns']}/{max(t['calls'] - 1, 0)}",
            t["reset_turns"], t["partial_turns"],
            fmt_num(t["expected_cached_tokens_on"]),
            fmt_num(t["expected_processed_tokens_on"]), hit,
            fmt_num(t["expected_prefill_saved_s_linear"]),
            fmt_num(t["expected_prefill_s_on_linear"]),
        ])
    print(md_table(["Session", "Full-prefix continuations", "Resets", "Partial",
                    "Est. cached tok", "Est. uncached tok", "Est. hit", "Est. prefill saved s",
                    "Est. prefill left s"], rows))
    print("\nEstimates: continuation turn reuses min(prompt_n, prev prompt_n + prev predicted_n - 1);"
          "\nreset/summary/rebuild turns reuse 0; saved ms = prompt_ms * cached/prompt_n (linear, rough).")

    short, long = pick_demos(sessions)
    print("\n## Demo picks\n")
    for label, s in (("short", short), ("long", long)):
        if s is None:
            print(f"- {label}: none")
            continue
        t = s["totals"]
        print(f"- {label}: {s['name']} - {t['calls']} calls, {t['tokens_in']} input tokens, "
              f"{t['prefill_s']} s archived prefill, {t['continuation_turns']} full-prefix "
              f"continuations, {t['summary_calls']} summary calls, est. hit "
              f"{(t['expected_hit_rate_on'] or 0) * 100:.1f}%")

    if args.detail:
        for s in sessions:
            print(f"\n### {s['name']} per-turn\n")
            rows = []
            for tr in s["turns"]:
                rows.append([
                    f"{tr['turn']:02d}", tr["messages"], tr["prompt_n"], tr["prompt_ms"],
                    tr["predicted_n"], tr["prefix_kind"],
                    f"{tr['common_prefix_messages']}/{tr['prev_messages']}"
                    if tr["prev_messages"] is not None else "-",
                    tr["expected_cached_tokens_on"], tr["expected_processed_tokens_on"],
                    ("summary (aborted)" if tr["aborted_summary"] else "summary") if tr["is_summary"]
                    else ("summary (aborted)" if tr["aborted_summary"]
                          else ("ok" if tr["completed"] else "aborted")),
                    tr["expected_basis"],
                ])
            print(md_table(["Turn", "Msgs", "prompt_n", "prompt_ms", "pred_n", "Prefix",
                            "Common/prev msgs", "Est. cached", "Est. uncached", "Kind",
                            "Basis"], rows))

    if args.json:
        payload = {
            "schema": "qwen4-cache-expected/1",
            "root": str(root),
            "sessions": sessions,
            "demo_picks": {
                "short": short["name"] if short else None,
                "long": long["name"] if long else None,
            },
        }
        out = Path(args.json).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
