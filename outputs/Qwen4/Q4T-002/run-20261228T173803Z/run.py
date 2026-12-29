"""Q4T-002. Run from the study directory with Python 3.12."""
import sys, subprocess, threading, time, socket, json, hashlib, platform, shutil
from pathlib import Path
from datetime import datetime, timezone
from cases import TASKS, prompt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import experiment as e, tuned

l = e.l


def stamp():
    return datetime.now(timezone.utc).isoformat()


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def launch(root, label):
    d = root / label
    d.mkdir()
    selected = label[0] == "E"
    args = (tuned.command() if selected else e.b.command()) + ["--log-verbosity", "5"]
    order = list(TASKS)
    if label.endswith("2"):
        order.reverse()
    order = ["warmup"] + order
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind((l.HOST, l.PORT))
    l.write_json(
        d / "plan.json",
        dict(
            start=stamp(),
            order=order,
            command=args,
            trim=selected,
            before=l.gpu_memory(),
            host=l.host_memory(),
        ),
    )
    print(stamp(), label, flush=True)
    phase = ["load"]
    stop = threading.Event()
    with (d / "server.log").open("wb") as f:
        start = time.monotonic()
        with subprocess.Popen(
            args, env=l.server_environment(), stdout=f, stderr=f
        ) as proc:
            e.process = proc
            monitor = threading.Thread(
                target=e.sample, args=(d / "memory.jsonl", phase, stop)
            )
            monitor.start()
            try:
                (tuned.trim_after_load if selected else l.wait_ready)(proc)
                l.write_json(
                    d / "ready.json",
                    dict(seconds=time.monotonic() - start, utc=stamp()),
                )
                for name in order:
                    payload = e.read(e.ref / "request.json")
                    if name != "warmup":
                        payload["messages"][0]["content"] = prompt(name)
                    phase[0] = name
                    when = stamp()
                    t = time.monotonic()
                    reply = l.api("v1/chat/completions", payload)
                    wall = time.monotonic() - t
                    phase[0] = "idle"
                    l.write_json(
                        d / (name + ".json"),
                        dict(start=when, seconds=wall, request=payload, response=reply),
                    )
                    print(
                        label,
                        name,
                        round(wall, 3),
                        reply["timings"]["predicted_per_second"],
                        flush=True,
                    )
            finally:
                stop.set()
                if proc.poll() is None:
                    proc.terminate()
                monitor.join()
                e.process = None


if __name__ == "__main__":
    root = HERE / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    root.mkdir()
    for x in e.b.assets["files"]:
        if (l.WORK / "models" / x["rfilename"]).stat().st_size != x["size"]:
            raise RuntimeError("Incomplete model")
    files = (
        [HERE / f for f in ["protocol.md", "cases.py", "run.py"]]
        + [HERE.parent / f for f in ["baseline.py", "experiment.py", "tuned.py"]]
        + [
            HERE.parent.parent / "Arete-Baseline.py",
            l.SERVER,
            l.WORK / "qwen-assets.json",
            e.ref / "request.json",
        ]
    )
    l.write_json(
        root / "design.json",
        dict(
            utc=stamp(),
            order=["A1", "E1", "E2", "A2"],
            sha256={p.name: sha(p) for p in files},
            platform=platform.platform(),
            python=sys.version,
            gpu=subprocess.check_output(
                [
                    "nvidia-smi",
                    "--query-gpu=name,pci.bus_id,driver_version",
                    "--format=csv",
                ],
                text=True,
            ),
            docker=subprocess.check_output(
                ["docker", "image", "inspect", "--format", "{{.Id}}", l.DOCKER_IMAGE],
                text=True,
            ).strip(),
        ),
    )
    for p in files[:3]:
        shutil.copyfile(p, root / p.name)
    for label in e.read(root / "design.json")["order"]:
        launch(root, label)
