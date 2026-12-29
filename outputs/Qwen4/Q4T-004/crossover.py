"""Q4T-004. Reuse the prior scheduling warm-up, grammar and telemetry."""
import sys, subprocess, shutil, socket, threading, time, re
from pathlib import Path
from datetime import datetime, timezone

here = Path(__file__).resolve().parent
prev = here.parent / "Q4T-003"
sys.path.insert(0, str(prev))
import trial as q

e, l = q.e, q.l
target = prev / "run-20261228T174808Z" / "target.json"
order = ["A1", "B1", "C1", "D1", "D2", "C2", "B2", "A2"]


def blocks(g):
    start = dict(A=16, B=20, C=24, D=28)[g]
    return list(range(start, start + 4)) + list(range(32, 40))


def command(g):
    args = q.tuned.command()
    args[args.index("-ot") + 1] = (
        r"^blk\.(" + "|".join(map(str, blocks(g))) + r")\.ffn_.*_exps\.weight=CPU"
    )
    return args + ["--log-verbosity", "5"]


def placement(log, g):
    text = log.read_text(encoding="utf8", errors="replace")
    hits = re.findall(
        r"tensor blk\.(\d+)\.ffn_(gate|up|down)_exps\.weight \((\d+) MiB (\w+)\) buffer type overridden to (\w+)",
        text,
    )
    assert len(hits) == 36 and {(int(i), k) for i, k, *_ in hits} == {
        (i, k) for i in blocks(g) for k in ["gate", "up", "down"]
    }, hits
    for i, k, m, t, b in hits:
        assert b in ["CPU", "CUDA_Host"]
        assert (int(m), t) == (
            (144, "q4_K")
            if k == "down"
            else (110, "iq3_s")
            if int(i) < 24
            else (136, "iq4_xs")
        )
    for i, gpu in [(14, 0), (15, 1)]:
        assert re.search(
            r"layer +" + str(i) + " assigned to device CUDA" + str(gpu), text
        )
    gpu = re.findall(r"(CUDA[01]) model buffer size = +([\d.]+)", text)
    assert len(gpu) == 2
    return dict(tensors=hits, MiB=sum(int(x[2]) for x in hits), gpu=gpu)


def files():
    return [
        here / "crossover.py",
        here / "protocol.md",
        prev / "trial.py",
        target,
        here.parent / "baseline.py",
        here.parent / "tuned.py",
        here.parent / "experiment.py",
        here.parent.parent / "Arete-Baseline.py",
        l.SERVER,
        l.WORK / "qwen-assets.json",
        e.ref / "request.json",
        e.ref / "response-1.json",
    ]


def launch(root, label):
    d = root / label
    d.mkdir()
    args = command(label[0])
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind((l.HOST, l.PORT))
    l.write_json(
        d / "plan.json",
        dict(utc=q.now(), command=args, before=l.gpu_memory(), host=l.host_memory()),
    )
    print(q.now(), label, flush=True)
    phase = ["load"]
    stop = threading.Event()
    ids = e.read(target)
    start = time.monotonic()
    with (d / "server.log").open("wb") as f, subprocess.Popen(
        args, env=l.server_environment(), stdout=f, stderr=f
    ) as proc:
        e.process = proc
        monitor = threading.Thread(
            target=e.sample, args=(d / "memory.jsonl", phase, stop)
        )
        monitor.start()
        try:
            q.tuned.trim_after_load(proc)
            l.write_json(
                d / "ready.json", dict(utc=q.now(), seconds=time.monotonic() - start)
            )
            l.write_json(d / "placement.json", placement(d / "server.log", label[0]))
            assert (
                l.api("tokenize", dict(content=e.content(e.ref, 1), add_special=False))[
                    "tokens"
                ][:192]
                == ids
            )
            for name in ["warmup", "fixed1", "fixed2"]:
                force = name != "warmup"
                payload = q.fixed(ids) if force else q.chat(name)
                phase[0] = name
                when = q.now()
                t = time.monotonic()
                r = l.api("completion" if force else "v1/chat/completions", payload)
                wall = time.monotonic() - t
                phase[0] = "idle"
                l.write_json(
                    d / (name + ".json"),
                    dict(start=when, seconds=wall, request=payload, response=r),
                )
                print(
                    label,
                    name,
                    round(wall, 3),
                    round(r["timings"]["predicted_per_second"], 3),
                    flush=True,
                )
                assert r["timings"]["cache_n"] == 0
                if force:
                    assert r["tokens"] == ids and r["timings"]["predicted_n"] == 192
        finally:
            stop.set()
            if proc.poll() is None:
                proc.terminate()
            monitor.join()
            e.process = None


if __name__ == "__main__":
    root = here / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    root.mkdir()
    for item in e.b.assets["files"]:
        assert (l.WORK / "models" / item["rfilename"]).stat().st_size == item["size"]
    for p in files()[:4]:
        shutil.copyfile(p, root / p.name)
    l.write_json(
        root / "design.json",
        dict(
            utc=q.now(),
            order=order,
            sha256={p.name: q.sha(p) for p in files()},
            gpu=subprocess.check_output(
                [
                    "nvidia-smi",
                    "--query-gpu=name,pci.bus_id,driver_version",
                    "--format=csv",
                ],
                text=True,
            ),
            python=sys.version,
        ),
    )
    for label in order:
        launch(root, label)
