"""Run the 20-task functional suite against an ALREADY-RUNNING llama.cpp server.

Usage:
    python -B run_suite.py --label <name> --out <results.json>
        [--only name1,name2]
        [--base-url http://127.0.0.1:18988/v1]
        [--model qwen4-35b-a3b-ud-q3-k-xl]

This script never starts, stops, or probes for a server beyond the single
chat-completions POST per task.  If the server is not reachable, each task is
recorded as a request error (0 passes) and the run continues.

Grading executes the returned function in Node (v24 on host) through a temporary
harness file.  Arguments are cloned from JSON fresh per test and deep-frozen, so
functions that mutate their inputs throw and fail.  Return values are compared
with util.isDeepStrictEqual (assert.deepStrictEqual semantics).
"""
import argparse
import hashlib
import json
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from tasks import TASKS

TIMING_FIELDS = (
    "prompt_n",
    "prompt_ms",
    "predicted_n",
    "predicted_ms",
    "predicted_per_second",
    "cache_n",
)

DEFAULT_BASE_URL = "http://127.0.0.1:18988/v1"
DEFAULT_MODEL = "qwen4-35b-a3b-ud-q3-k-xl"

MAX_TOKENS = 1500
TEMPERATURE = 0
SEED = 42


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def strip_fences(text):
    """Return the code inside a Markdown fence if the answer is fenced."""
    s = text.strip()
    if not s or "```" not in s:
        return s
    # 1) Standard fenced block: opener line (optional language) + newline + code + fence.
    m = re.search(r"```[A-Za-z0-9_+-]*[ \t]*\r?\n(.*?)```", s, re.S)
    if m:
        return m.group(1).strip()
    # 2) Single-line fence: ```js code``` or ```code```.
    m = re.search(
        r"```(?:(?:js|javascript|mjs|cjs|ts|typescript|node)[ \t]+)?(.*?)```",
        s,
        re.S | re.I,
    )
    if m:
        return m.group(1).strip()
    # 3) Unclosed fence: drop a leading opener and/or trailing fence marker.
    if s.startswith("```"):
        s = s[3:]
        m2 = re.match(r"[A-Za-z0-9_+-]+[ \t]*\r?\n", s)
        if m2:
            s = s[m2.end() :]
    if s.endswith("```"):
        s = s[:-3]
    return s.strip()


def make_payload(model, prompt):
    """Same request shape as the archived benchmark request.json."""
    return {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": TEMPERATURE,
        "seed": SEED,
        "max_tokens": MAX_TOKENS,
        "cache_prompt": False,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }


def post_json(url, payload, timeout):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", errors="replace")[:600]
        except Exception:
            pass
        raise RuntimeError("HTTP %s from %s: %s" % (e.code, url, detail)) from None
    try:
        return json.loads(body)
    except json.JSONDecodeError as e:
        raise RuntimeError("non-JSON reply from %s: %s; body[:400]=%r" % (url, e, body[:400])) from None


def extract_content(reply):
    """Return (content, finish_reason); raises ValueError if shape is unusable."""
    if not isinstance(reply, dict):
        raise ValueError("reply is not a JSON object")
    choices = reply.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ValueError("reply has no choices")
    choice = choices[0]
    if not isinstance(choice, dict):
        raise ValueError("reply choice is not an object")
    msg = choice.get("message")
    if not isinstance(msg, dict):
        raise ValueError("reply choice has no message object")
    content = msg.get("content")
    if not isinstance(content, str):
        raise ValueError("reply message.content is missing or not a string")
    return content, choice.get("finish_reason")


_HARNESS_TEMPLATE = r"""(function () {
  const __q4util = process.getBuiltinModule("node:util");
  const __q4fs = process.getBuiltinModule("node:fs");
  const __q4cases = __CASES__;
  const __q4resultPath = process.argv[2];
  const __q4total = __q4cases.length;
  const __q4out = { ok: true, pass: 0, total: __q4total, failed: [], errors: [], error: null };
  function __q4brief(v) {
    try {
      const s = JSON.stringify(v);
      if (s === undefined) return String(v);
      return s.length > 240 ? s.slice(0, 240) + "..." : s;
    } catch (e) {
      return String(v);
    }
  }
  function __q4finish() {
    try {
      __q4fs.writeFileSync(__q4resultPath, JSON.stringify(__q4out), "utf8");
    } catch (e) {}
  }
  function __q4freeze(v) {
    if (v && typeof v === "object" && !Object.isFrozen(v)) {
      Object.freeze(v);
      for (const k of Object.keys(v)) __q4freeze(v[k]);
    }
    return v;
  }
  let __q4fn = null;
  try {
    __q4fn = typeof __NAME__ === "function" ? __NAME__ : null;
  } catch (e) {
    __q4fn = null;
  }
  if (__q4fn === null) {
    __q4out.ok = false;
    __q4out.error = "function __NAME__ is not defined as a function after evaluating the answer";
    for (let i = 0; i < __q4total; i++) __q4out.failed.push(i);
    __q4finish();
    return;
  }
  for (let i = 0; i < __q4total; i++) {
    const expected = __q4cases[i][1];
    let args;
    try {
      args = __q4freeze(JSON.parse(JSON.stringify(__q4cases[i][0])));
    } catch (e) {
      __q4out.failed.push(i);
      __q4out.errors.push("case " + i + ": bad args: " + (e && e.message ? e.message : String(e)));
      continue;
    }
    try {
      const actual = __q4fn(...args);
      if (__q4util.isDeepStrictEqual(actual, expected)) {
        __q4out.pass += 1;
      } else {
        __q4out.failed.push(i);
        __q4out.errors.push("case " + i + ": expected " + __q4brief(expected) + " got " + __q4brief(actual));
      }
    } catch (e) {
      __q4out.failed.push(i);
      __q4out.errors.push("case " + i + ": threw " + (e && e.message ? e.message : String(e)));
    }
  }
  __q4out.ok = __q4out.pass === __q4total;
  __q4finish();
})();
"""


def build_harness(name, source, cases_json):
    """Combine model source + grading IIFE into one CommonJS script.

    Top-level `function name(...) {}` and `const name = (...) => ...` bindings
    both live in the script's module scope and are visible to the appended IIFE.
    """
    template = _HARNESS_TEMPLATE.replace("__NAME__", name).replace("__CASES__", cases_json)
    return source.rstrip() + "\n;\n" + template


def _diagnostic_from_process(returncode, stdout, stderr, temp_dir):
    parts = []
    if returncode is not None:
        parts.append("node exit code %s" % returncode)
    text = (stderr or "").strip() or (stdout or "").strip()
    if text:
        text = text.replace(str(temp_dir), "<harness>")
        text = re.sub(r"\s+", " ", text)
        if len(text) > 600:
            text = text[:600] + "..."
        parts.append(text)
    return "answer failed to load in Node (" + "; ".join(parts) + ")"


def grade_source(name, source, tests, node=None, timeout=15.0):
    """Grade one JS function source against tests using a temp Node harness.

    Returns dict: ok, pass, total, failed_tests, errors, error.
    Never raises for model/JS errors; those become a diagnostic with 0 passes.
    """
    total = len(tests)
    node_bin = node or shutil.which("node") or "node"
    base = {
        "ok": False,
        "pass": 0,
        "total": total,
        "failed_tests": list(range(total)),
        "errors": [],
        "error": None,
    }
    if not isinstance(source, str) or not source.strip():
        base["error"] = "empty answer source"
        return base
    try:
        cases_json = json.dumps(tests, ensure_ascii=True, allow_nan=False)
    except (TypeError, ValueError) as e:
        base["error"] = "tests are not JSON-serializable: %s" % e
        return base
    with tempfile.TemporaryDirectory(prefix="qwen4suite-") as td:
        temp_dir = Path(td)
        harness_path = temp_dir / "harness.js"
        result_path = temp_dir / "result.json"
        harness_path.write_text(build_harness(name, source, cases_json), encoding="utf-8")
        try:
            proc = subprocess.run(
                [node_bin, str(harness_path), str(result_path)],
                cwd=str(temp_dir),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            base["error"] = "node harness timed out after %ss" % timeout
            return base
        except OSError as e:
            base["error"] = "could not run node (%r): %s" % (node_bin, e)
            return base
        if not result_path.exists():
            base["error"] = _diagnostic_from_process(proc.returncode, proc.stdout, proc.stderr, temp_dir)
            return base
        try:
            res = json.loads(result_path.read_text(encoding="utf-8"))
        except Exception as e:
            base["error"] = "could not parse harness result: %s" % e
            return base
    out = {
        "ok": bool(res.get("ok")),
        "pass": int(res.get("pass") or 0),
        "total": total,
        "failed_tests": [int(x) for x in (res.get("failed") or [])],
        "errors": [str(x) for x in (res.get("errors") or [])],
        "error": res.get("error"),
    }
    if out["error"] is None and out["pass"] != total and not out["failed_tests"]:
        out["failed_tests"] = list(range(total))
    return out


def compute_summary(rows):
    tasks_total = len(rows)
    tasks_fully_passed = sum(
        1
        for r in rows
        if not r.get("request_error")
        and not r.get("error")
        and r["total"] > 0
        and r["pass"] == r["total"]
    )
    tests_passed = sum(r["pass"] for r in rows)
    tests_total = sum(r["total"] for r in rows)
    tps = []
    for r in rows:
        v = (r.get("timings") or {}).get("predicted_per_second")
        if isinstance(v, (int, float)):
            tps.append(float(v))
    walls = [r["wall_seconds"] for r in rows if isinstance(r.get("wall_seconds"), (int, float))]
    return {
        "tasks": tasks_total,
        "tasks_fully_passed": tasks_fully_passed,
        "tests_passed": tests_passed,
        "tests_total": tests_total,
        "pass_rate": round(tests_passed / tests_total, 4) if tests_total else None,
        "mean_decode_tps": round(statistics.mean(tps), 3) if tps else None,
        "total_wall_seconds": round(sum(walls), 3) if walls else None,
        "mean_wall_seconds": round(statistics.mean(walls), 3) if walls else None,
    }


def build_document(label, model, base_url, selected, rows, started_utc, complete):
    doc = {
        "label": label,
        "model": model,
        "base_url": base_url,
        "started_utc": started_utc,
        "finished_utc": utc_now() if complete else None,
        "complete": complete,
        "selection": selected,
        "request_params": {
            "temperature": TEMPERATURE,
            "seed": SEED,
            "max_tokens": MAX_TOKENS,
            "cache_prompt": False,
            "stream": False,
            "chat_template_kwargs": {"enable_thinking": False},
        },
        "tasks": rows,
        "summary": compute_summary(rows),
    }
    return doc


def write_json(path, doc):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8")


def parse_only(only):
    if only is None:
        return list(TASKS)
    requested = [x.strip() for x in only.split(",") if x.strip()]
    if not requested:
        raise ValueError("--only selected no task names")
    unknown = [x for x in requested if x not in TASKS]
    if unknown:
        raise ValueError("unknown task name(s) in --only: %s (valid: %s)" % (", ".join(unknown), ", ".join(TASKS)))
    wanted = set(requested)
    return [name for name in TASKS if name in wanted]


def short(text, limit=100):
    text = re.sub(r"\s+", " ", str(text))
    return text if len(text) <= limit else text[: limit - 3] + "..."


def run(args):
    selected = parse_only(args.only)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    answers_dir = Path(str(out_path) + ".answers")
    answers_dir.mkdir(parents=True, exist_ok=True)

    url = args.base_url.rstrip("/") + "/chat/completions"
    node_bin = shutil.which("node")
    if node_bin is None:
        print("warning: node not found on PATH; grading will fail per task", flush=True)

    started_utc = utc_now()
    rows = []
    total = len(selected)

    for idx, name in enumerate(selected):
        task = TASKS[name]
        tests = task["tests"]
        row = {
            "name": name,
            "index": idx,
            "wall_seconds": None,
            "timings": {k: None for k in TIMING_FIELDS},
            "finish_reason": None,
            "pass": 0,
            "total": len(tests),
            "failed_tests": list(range(len(tests))),
            "errors": [],
            "error": None,
            "request_error": None,
            "answer_sha256": None,
            "clean_sha256": None,
            "generated_text_length": 0,
            "answer_file": None,
        }
        try:
            payload = make_payload(args.model, task["prompt"])
            t0 = time.perf_counter()
            reply = post_json(url, payload, args.timeout)
            row["wall_seconds"] = round(time.perf_counter() - t0, 4)
            tim = reply.get("timings") if isinstance(reply, dict) else None
            if isinstance(tim, dict):
                row["timings"] = {k: tim.get(k) for k in TIMING_FIELDS}
            content, finish_reason = extract_content(reply)
            row["finish_reason"] = finish_reason

            row["generated_text_length"] = len(content)
            row["answer_sha256"] = sha256_text(content)
            answer_file = answers_dir / (name + ".txt")
            answer_file.write_text(content, encoding="utf-8")
            row["answer_file"] = str(answer_file)

            clean = strip_fences(content)
            row["clean_sha256"] = sha256_text(clean)
            graded = grade_source(name, clean, tests, node=node_bin, timeout=args.node_timeout)
            row["pass"] = graded["pass"]
            row["failed_tests"] = graded["failed_tests"]
            row["errors"] = graded["errors"]
            row["error"] = graded["error"]
        except Exception as e:
            msg = "%s: %s" % (type(e).__name__, e)
            row["request_error"] = short(msg, 400)
            row["error"] = row["request_error"]
            if row["wall_seconds"] is None:
                row["wall_seconds"] = None

        rows.append(row)
        doc = build_document(args.label, args.model, args.base_url, selected, rows, started_utc, complete=False)
        write_json(out_path, doc)

        tps = row["timings"].get("predicted_per_second")
        tps_txt = ("%.1f t/s" % tps) if isinstance(tps, (int, float)) else "n/a"
        wall_txt = ("%.2fs" % row["wall_seconds"]) if isinstance(row["wall_seconds"], (int, float)) else "n/a"
        verdict = "PASS" if row["pass"] == row["total"] and not row["error"] else "FAIL"
        line = "[%2d/%2d] %-22s %s %d/%d  wall=%s  decode=%s  tokens=%s" % (
            idx + 1,
            total,
            name,
            verdict,
            row["pass"],
            row["total"],
            wall_txt,
            tps_txt,
            row["timings"].get("predicted_n"),
        )
        if row["failed_tests"]:
            line += "  failed=%s" % row["failed_tests"]
        if row["error"]:
            line += "  error=%s" % short(row["error"], 90)
        elif row["errors"]:
            line += "  first=%s" % short(row["errors"][0], 90)
        print(line, flush=True)

    doc = build_document(args.label, args.model, args.base_url, selected, rows, started_utc, complete=True)
    write_json(out_path, doc)
    s = doc["summary"]
    print(
        "SUMMARY label=%s tasks_fully_passed=%d/%d tests=%d/%d mean_decode_tps=%s total_wall=%ss out=%s"
        % (
            args.label,
            s["tasks_fully_passed"],
            s["tasks"],
            s["tests_passed"],
            s["tests_total"],
            s["mean_decode_tps"],
            s["total_wall_seconds"],
            out_path,
        ),
        flush=True,
    )
    return doc


def build_parser():
    ap = argparse.ArgumentParser(description="Run the 20-task Qwen4 functional suite against a running llama.cpp server.")
    ap.add_argument("--label", required=True, help="label for this configuration/run, e.g. tuned or mtp3")
    ap.add_argument("--out", required=True, help="path to results JSON (written incrementally)")
    ap.add_argument("--only", default=None, help="comma-separated task names to run (TASKS order preserved)")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL, help="OpenAI-compatible base URL (default: %(default)s)")
    ap.add_argument("--model", default=DEFAULT_MODEL, help="model alias (default: %(default)s)")
    ap.add_argument("--timeout", type=float, default=600.0, help="per-request HTTP timeout seconds (default: %(default)s)")
    ap.add_argument("--node-timeout", type=float, default=15.0, help="per-task Node grading timeout seconds (default: %(default)s)")
    return ap


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        parse_only(args.only)
    except ValueError as e:
        parser.error(str(e))
    run(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
