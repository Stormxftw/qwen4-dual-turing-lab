"""Controlled single-stream run. Fixed prompts and weights, each runtime variant recorded."""
import sys, os, json, hashlib, statistics as st, time, re, socket, subprocess
from pathlib import Path
from datetime import datetime, timezone

root = Path(__file__).resolve().parent
q = root.parent
sys.path.insert(0, str(q))
import check_fast as c

l = c.lab
ref = q / "delivery/20261228T224126Z-tuned-cmd"
base = l.SERVER
work = l.WORK / "engine"


def load(p):
    return json.loads(p.read_text(encoding="utf8"))


def save(p, data):
    p.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")


def hashfile(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(variant):
    if not __debug__:
        raise RuntimeError("Assertions required")
    d = root / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + variant)
    d.mkdir()
    print(d, flush=True)
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind((l.HOST, l.PORT))
    exe = base if variant == "stock" else work / "local/bin" / "llama-server.exe"
    if variant in (
        "compatible",
        "streams",
        "lookup",
        "mtp",
        "mtp13",
        "head",
        "single",
        "three",
    ):
        exe = work / "compatible" / "llama-server.exe"
    cmd = c.tuned.command()
    cmd[0] = str(exe)
    assert cmd[1:] == load(ref / "start.json")["args"][1:]
    env = l.server_environment()
    if variant == "streams":
        env["GGML_CUDA_GRAPH_OPT"] = "1"
    if variant == "mtp13":
        cmd[cmd.index("-ot") + 1] = r"^blk\.(2[4-9]|3[0-6])\.ffn_.*_exps\.weight=CPU"
    if variant in ("head", "single", "three", "combined"):
        cmd[cmd.index("-ot") + 1] = r"^blk\.(2[4-9]|3[0-4]|40)\.ffn_.*_exps\.weight=CPU"
    if variant in ("mtp", "mtp13", "head", "single", "three", "combined"):
        cmd += [
            "--spec-type",
            "draft-mtp",
            "--spec-draft-n-max",
            "1" if variant == "single" else ("3" if variant == "three" else "2"),
        ]
    if variant == "lookup":
        cmd += [
            "--spec-type",
            "ngram-simple",
            "--spec-ngram-simple-size-n",
            "5",
            "--spec-ngram-simple-size-m",
            "8",
        ]
    dlls = [
        p
        for p in exe.parent.glob("*")
        if p.name
        in (
            "llama-server.exe",
            "llama-server-impl.dll",
            "ggml-cuda.dll",
            "ggml-base.dll",
            "ggml.dll",
            "llama.dll",
            "ggml-cpu.dll",
            "ggml-cpu-haswell.dll",
            "llama-common.dll",
        )
    ]
    save(
        d / "start.json",
        dict(
            args=cmd,
            graph_opt=env.get("GGML_CUDA_GRAPH_OPT"),
            gpu=l.gpu_memory(),
            sha256={p.name: hashfile(p) for p in dlls},
        ),
    )
    rows = []
    with (d / "server.log").open("wb") as log, subprocess.Popen(
        cmd, env=env, stdout=log, stderr=log
    ) as child:
        try:
            c.tuned.trim_after_load(child)
            assert l.api("v1/models")["data"][0]["id"] == l.ALIAS
            for name in ["warmup", *c.TASKS, "schedule"]:
                original = load(ref / (name + ".json"))
                payload = original["payload"]
                assert not payload["cache_prompt"]
                start = time.perf_counter()
                reply = l.api("v1/chat/completions", payload)
                wall = time.perf_counter() - start
                save(
                    d / (name + ".json"),
                    dict(payload=payload, reply=reply, wall=wall, gpu=l.gpu_memory()),
                )
                t = reply["timings"]
                ans = reply["choices"][0]
                text = ans["message"]["content"]
                assert t["cache_n"] == 0 and ans["finish_reason"] == "stop" and text
                row = dict(
                    name=name,
                    tps=t["predicted_per_second"],
                    tokens=t["predicted_n"],
                    seconds=wall,
                    sha=hashlib.sha256(text.encode()).hexdigest(),
                    ms=t["predicted_ms"],
                    exact=text == original["reply"]["choices"][0]["message"]["content"],
                )
                print(name, round(row["tps"], 2), row["exact"], flush=True)
                if variant == "profile":
                    break
                if name != "warmup":
                    rows.append(row)
        finally:
            if child.poll() is None:
                child.terminate()
    if variant == "profile":
        raw = re.findall(
            rb"QPROFILE (\d+) (\d+) (\d+) (\d+) (\d+)", (d / "server.log").read_bytes()
        )
        numbers = [list(map(int, r)) for r in raw]
        save(d / "splits.json", numbers)
        print(
            "splits total/cpu, inputs incl waits, cpu, enqueue us",
            len(numbers),
            [st.median(v) for v in zip(*numbers[-350:])],
        )
        return
    save(d / "results.json", rows)
    print(
        "mean",
        st.mean(r["tps"] for r in rows),
        "aggregate",
        1000 * sum(r["tokens"] - 1 for r in rows) / sum(r["ms"] for r in rows),
        "wall",
        sum(r["seconds"] for r in rows),
    )


if __name__ == "__main__":
    for variant in sys.argv[1:]:
        run(variant)
