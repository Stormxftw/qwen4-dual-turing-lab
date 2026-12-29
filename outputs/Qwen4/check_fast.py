"""Exercise local Qwen launch profiles on uncached, unrestricted code generation."""
import sys, time, socket, json, subprocess, statistics, hashlib
from pathlib import Path
import tuned, experiment
from datetime import datetime, timezone

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here / "Q4T-002"))
from cases import TASKS, prompt

lab = tuned.lab


def bench(label):
    via_cmd = label.endswith("-cmd")
    label = label.removesuffix("-cmd")
    assert label in ["fast", "tuned", "stock"] and (not via_cmd or label != "stock")
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind((lab.HOST, lab.PORT))
    d = (
        here
        / "delivery"
        / (
            datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            + "-"
            + label
            + ("-cmd" if via_cmd else "")
        )
    )
    d.mkdir(parents=True)
    if label == "tuned":
        args = tuned.command()
    elif label == "stock":
        args = tuned.b.command()
    else:
        import fast

        args = fast.command()
    print(d, flush=True)
    lab.write_json(d / "start.json", dict(args=args, gpu=lab.gpu_memory()))
    if via_cmd:
        args = [
            str(
                here
                / (
                    "Start-Qwen4-Fast.cmd"
                    if label == "fast"
                    else "Start-Qwen4-Turing.cmd"
                )
            )
        ]
    rows = []
    with (d / "server.log").open("w") as f, subprocess.Popen(
        args, env=lab.server_environment(), stdout=f, stderr=f
    ) as child:
        try:
            if via_cmd:
                deadline = time.monotonic() + 360
                while (label.upper() + " READY http").encode() not in (
                    d / "server.log"
                ).read_bytes():
                    if child.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError(d)
                    time.sleep(0.25)
                assert lab.api("v1/models")["data"][0]["id"] == lab.ALIAS
            elif label == "stock":
                lab.wait_ready(child)
            else:
                tuned.trim_after_load(child)
            for name in ["warmup", *TASKS, "schedule"]:
                payload = experiment.read(experiment.ref / "request.json")
                if name in TASKS:
                    payload["messages"][0]["content"] = prompt(name)
                assert not payload["cache_prompt"]
                start = time.perf_counter()
                reply = lab.api("v1/chat/completions", payload)
                wall = time.perf_counter() - start
                lab.write_json(
                    d / (name + ".json"),
                    dict(payload=payload, reply=reply, wall=wall, gpu=lab.gpu_memory()),
                )
                t = reply["timings"]
                c = reply["choices"][0]
                result = c["message"]["content"]
                assert t["cache_n"] == 0 and c["finish_reason"] == "stop" and result
                row = dict(
                    name=name,
                    tps=t["predicted_per_second"],
                    tokens=t["predicted_n"],
                    seconds=wall,
                    sha=hashlib.sha256(result.encode()).hexdigest(),
                )
                print(row, flush=True)
                if name != "warmup":
                    rows.append(row)
            lab.write_json(d / "results.json", rows)
        finally:
            if child.poll() is None:
                if via_cmd:
                    subprocess.run(
                        ["taskkill", "/PID", str(child.pid), "/T", "/F"], check=True
                    )
                else:
                    child.terminate()
    print(
        "mean",
        statistics.mean(r["tps"] for r in rows),
        "seconds",
        sum(r["seconds"] for r in rows),
        flush=True,
    )


if __name__ == "__main__":
    for label in sys.argv[1:]:
        bench(label)
