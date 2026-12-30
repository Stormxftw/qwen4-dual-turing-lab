"""Rework experiment runner: fresh server per variant, reference prompts, optional suite.

Additive only. Writes under outputs/Qwen4/rework/runs/<utc>-<variant>/.
Usage: python -B run_variant.py --variant tuned --ref --suite suite/run_suite.py
"""
import argparse
import hashlib
import json
import os
import re
import socket
import statistics
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REWORK = HERE.parent
QWEN = REWORK.parent
sys.path.insert(0, str(QWEN))
sys.path.insert(0, str(QWEN / "Q4T-002"))

import tuned  # noqa: E402
import baseline as b  # noqa: E402
from cases import TASKS, tests  # noqa: E402

lab = tuned.lab
REF = QWEN / "delivery" / "20261228T224126Z-tuned-cmd"
COMPAT = lab.WORK / "engine" / "compatible" / "llama-server.exe"
REF_NAMES = ["warmup", "lowerBound", "unpack", "retryIds", "rotate", "minCoins", "schedule"]


def variant_command(variant):
    cmd = tuned.command()
    env = lab.server_environment()
    trim = True
    if variant.startswith("mtp"):
        cmd[0] = str(COMPAT)
        cmd[cmd.index("-ot") + 1] = r"^blk\.(2[4-9]|3[0-4]|40)\.ffn_.*_exps\.weight=CPU"
        cmd += ["--spec-type", "draft-mtp", "--spec-draft-n-max", "3"]
    if variant == "tuned_notrim":
        trim = False
    if variant == "tuned_tb8":
        cmd += ["-tb", "8"]
    if variant == "tuned_f16kv":
        cmd[cmd.index("-ctk") + 1] = "f16"
        cmd[cmd.index("-ctv") + 1] = "f16"
    if variant == "mtp3_f16kv":
        cmd[cmd.index("-ctk") + 1] = "f16"
        cmd[cmd.index("-ctv") + 1] = "f16"
    if variant == "mtp3_notrim":
        trim = False
    if variant == "mtp3_nodraft":
        cmd += ["--spec-draft-p-min", "1.01"]
    if variant == "mtp3_ub1":
        cmd[cmd.index("-ub") + 1] = "1"
        cmd[cmd.index("--spec-draft-n-max") + 1] = "0"
        cmd += ["--spec-draft-n-ubatch", "128"]
    if variant == "tuned_nommap":
        cmd += ["--load-mode", "none"]
    if variant == "tuned_fullblock":
        cmd[cmd.index("-ot") + 1] = r"^blk\.(2[4-9]|3[0-4])\.=CPU"
    if variant == "tuned_poll0":
        cmd += ["--poll", "0"]
    if variant == "tuned_tb8_poll0":
        cmd += ["-tb", "8", "--poll", "0"]
    return cmd, env, trim


def strip_fences(text):
    m = re.fullmatch(r"\s*```(?:js|javascript)?\s*\n(.*?)\n```\s*", text, re.DOTALL)
    return (m.group(1) if m else text).strip()


def grade_ref(name, text, run_dir):
    source = strip_fences(text)
    suite = lab.TESTS if name == "schedule" else tests(name)
    f = run_dir / ("grade-" + name + ".mjs")
    f.write_text(source + "\n" + suite, encoding="utf-8")
    try:
        r = subprocess.run(["node", str(f)], capture_output=True, text=True, timeout=30)
        return dict(returncode=r.returncode, output=r.stdout[-1500:], error=r.stderr[-800:])
    except subprocess.TimeoutExpired:
        return dict(returncode=-9, output="", error="timeout")


def clock_sampler(stop, path, ready_flag):
    with path.open("w", encoding="utf-8") as fh:
        while not stop.is_set():
            try:
                g = lab.gpu_memory()
                fh.write(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),
                                         ready=ready_flag[0],
                                         gpus=[{k: v[k] for k in ("index", "memory.used", "memory.free",
                                                                  "utilization.gpu", "temperature.gpu",
                                                                  "clocks.sm", "clocks.mem")} for v in g])) + "\n")
                fh.flush()
            except Exception as e:  # noqa: BLE001
                fh.write(json.dumps(dict(error=repr(e))) + "\n")
            stop.wait(0.5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True)
    ap.add_argument("--ref", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--suite", default="")
    ap.add_argument("--suite-label", default="")
    ap.add_argument("--suite-timeout", type=int, default=1800)
    args = ap.parse_args()

    cmd, env, trim = variant_command(args.variant)
    run_dir = REWORK / "runs" / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + args.variant)
    run_dir.mkdir(parents=True)
    print("RUN", run_dir, flush=True)
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind((lab.HOST, lab.PORT))
    (run_dir / "start.json").write_text(json.dumps(dict(
        variant=args.variant, args=cmd, trim=trim, started=datetime.now(timezone.utc).isoformat(),
        gpu_before=lab.gpu_memory()), indent=2), encoding="utf-8")
    rows = []
    stop = threading.Event()
    ready_flag = [False]
    sampler = threading.Thread(target=clock_sampler, args=(stop, run_dir / "clocks.jsonl", ready_flag), daemon=True)
    sampler.start()
    server = None
    try:
        with (run_dir / "server.log").open("wb") as log:
            t0 = time.monotonic()
            server = subprocess.Popen(cmd, env=env, stdout=log, stderr=log)
            if trim:
                tuned.trim_after_load(server)
            else:
                lab.wait_ready(server)
            load_s = time.monotonic() - t0
            ready_flag[0] = True
            (run_dir / "ready.json").write_text(json.dumps(dict(seconds=load_s, gpu=lab.gpu_memory()), indent=2))
            print("READY", round(load_s, 1), "s", [(g["memory.free"], g["name"]) for g in lab.gpu_memory()], flush=True)
            if args.ref:
                names = REF_NAMES if not args.only else args.only.split(",")
                for name in names:
                    refj = json.loads((REF / (name + ".json")).read_text(encoding="utf-8"))
                    payload = refj["payload"]
                    wall0 = time.perf_counter()
                    reply = lab.api("v1/chat/completions", payload, timeout=360)
                    wall = time.perf_counter() - wall0
                    text = reply["choices"][0]["message"]["content"]
                    ref_text = refj["reply"]["choices"][0]["message"]["content"]
                    row = dict(name=name, tps=reply["timings"]["predicted_per_second"],
                               prompt_tps=reply["timings"].get("prompt_per_second"),
                               prompt_n=reply["timings"].get("prompt_n"),
                               predicted_n=reply["timings"]["predicted_n"],
                               prompt_ms=reply["timings"].get("prompt_ms"),
                               predicted_ms=reply["timings"].get("predicted_ms"),
                               cache_n=reply["timings"].get("cache_n"),
                               wall=wall, exact=text == ref_text,
                               finish=reply["choices"][0].get("finish_reason"),
                               sha=hashlib.sha256(text.encode()).hexdigest())
                    if name != "warmup":
                        row["grade"] = grade_ref(name, text, run_dir)
                    (run_dir / (name + ".json")).write_text(json.dumps(
                        dict(payload=payload, reply=reply, wall=wall, row=row), indent=2), encoding="utf-8")
                    rows.append(row)
                    print(name, round(row["tps"], 2), "t/s", "exact" if row["exact"] else "DIFF",
                          (row.get("grade") or {}).get("returncode"), (row.get("grade") or {}).get("output", "").strip().splitlines()[-1:], flush=True)
            if args.suite:
                out = run_dir / ("suite-" + (args.suite_label or args.variant) + ".json")
                scmd = [sys.executable, "-B", str(Path(args.suite)), "--label", args.suite_label or args.variant,
                        "--out", str(out)]
                print("SUITE", " ".join(scmd), flush=True)
                r = subprocess.run(scmd, timeout=args.suite_timeout)
                print("SUITE rc", r.returncode, flush=True)
    finally:
        ready_flag[0] = False
        stop.set()
        sampler.join(timeout=3)
        if server is not None and server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=15)
            except subprocess.TimeoutExpired:
                server.kill()
        time.sleep(2)
        (run_dir / "end.json").write_text(json.dumps(dict(
            ended=datetime.now(timezone.utc).isoformat(), gpu_after=lab.gpu_memory()), indent=2))
    # summarize
    real = [r for r in rows if r["name"] != "warmup"]
    if real:
        print("SUMMARY", args.variant, "tps_mean", round(statistics.mean(r["tps"] for r in real), 2),
              "exact", sum(r["exact"] for r in real), "/", len(real),
              "graded", sum((r.get("grade") or {}).get("returncode") == 0 for r in real), "/", len(real), flush=True)
    (run_dir / "summary.json").write_text(json.dumps(dict(variant=args.variant, load_seconds=load_s, rows=rows), indent=2))


if __name__ == "__main__":
    main()
