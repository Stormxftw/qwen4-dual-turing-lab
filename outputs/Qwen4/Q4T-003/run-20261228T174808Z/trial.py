from pathlib import Path
import sys, subprocess, json, re, time, socket, threading, hashlib, shutil
from datetime import datetime, timezone
from urllib.error import HTTPError

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here.parent), str(here.parent / "Q4T-002")]
import tuned, experiment as e
from cases import TASKS, prompt

l = e.l


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def command(group):
    args = tuned.command()
    blocks = "1[5-9]|2[0-3]" if group == "P" else "2[4-9]|3[0-2]"
    args[args.index("-ot") + 1] = (
        r"^blk\.(" + blocks + r"|3[7-9])\.ffn_.*_exps\.weight=CPU"
    )
    return args + ["--log-verbosity", "5"]


def placement(log, group):
    text = log.read_text(encoding="utf8", errors="replace")
    hits = re.findall(
        r"tensor blk\.(\d+)\.ffn_(gate|up|down)_exps.weight \((\d+) MiB (\w+)\) buffer type overridden to (\w+)",
        text,
    )
    blocks = list(range(15, 24) if group == "P" else range(24, 33)) + [37, 38, 39]
    assert len(hits) == 36 and {(int(i), k) for i, k, *_ in hits} == {
        (i, k) for i in blocks for k in ["gate", "up", "down"]
    }, hits
    assert all(x[-1] in ["CUDA_Host", "CPU"] for x in hits)
    for i, gpu in [(14, 0), (15, 1)]:
        assert re.search(
            r"layer +" + str(i) + " assigned to device CUDA" + str(gpu), text
        )
    return dict(
        tensors=hits,
        MiB=sum(int(x[2]) for x in hits),
        gpu=re.findall(r"(CUDA[01]) model buffer size = +([\d.]+)", text),
    )


def chat(name):
    p = e.read(e.ref / "request.json")
    if name != "warmup":
        p["messages"][0]["content"] = (
            prompt(name) if name in TASKS else "Reply with only the answer to 3 + 5."
        )
        p.update(logprobs=True, top_logprobs=5)
    return p


def fixed(ids):
    return dict(
        prompt="Write a JavaScript function for scheduling. Return the implementation only.\n",
        grammar="root ::= " + " ".join("<[" + str(x) + "]>" for x in ids),
        n_predict=len(ids),
        temperature=0,
        seed=42,
        cache_prompt=False,
        return_tokens=True,
        stream=False,
    )


def preflight():
    d = here / ("pilot-" + datetime.now(timezone.utc).strftime("%H%M%S"))
    d.mkdir()
    with socket.socket() as s:
        s.bind((l.HOST, l.PORT))
    with (d / "server.log").open("wb") as f, subprocess.Popen(
        command("P"), env=l.server_environment(), stdout=f, stderr=f
    ) as proc:
        try:
            tuned.trim_after_load(proc)
            try:
                ids = l.api(
                    "tokenize",
                    dict(
                        content="A short preflight with fixed token IDs.",
                        add_special=False,
                    ),
                )["tokens"]
                r = l.api("completion", fixed(ids))
                l.write_json(d / "fixed.json", r)
                print(ids, r["tokens"], r["timings"], flush=True)
                c = l.api("v1/chat/completions", chat("pilot"))
                l.write_json(d / "chat.json", c)
                print(c["choices"][0], flush=True)
            except HTTPError as exc:
                print(exc.read()[:500])
                raise
        finally:
            if proc.poll() is None:
                proc.terminate()
    print(placement(d / "server.log", "P"))


if __name__ == "__main__" and "--pilot" in sys.argv:
    preflight()


def run():
    root = here / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    root.mkdir()
    files = [
        here / "trial.py",
        here / "protocol.md",
        here.parent / "Q4T-002" / "cases.py",
        here.parent / "baseline.py",
        here.parent / "tuned.py",
        here.parent / "experiment.py",
        here.parent.parent / "Arete-Baseline.py",
        l.SERVER,
        l.WORK / "qwen-assets.json",
        e.ref / "request.json",
        e.ref / "response-1.json",
    ]
    for item in e.b.assets["files"]:
        assert (l.WORK / "models" / item["rfilename"]).stat().st_size == item["size"]
    for p in files[:3]:
        shutil.copyfile(p, root / p.name)
    l.write_json(
        root / "design.json",
        dict(
            utc=now(),
            order=["P1", "L1", "L2", "P2"],
            sha256={p.name: sha(p) for p in files},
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
    for label in e.read(root / "design.json")["order"]:
        d = root / label
        d.mkdir()
        args = command(label[0])
        names = list(TASKS)
        if label[-1] == "2":
            names.reverse()
        names = ["warmup", "fixed1", "fixed2"] + names
        l.write_json(
            d / "plan.json",
            dict(
                utc=now(),
                command=args,
                order=names,
                before=l.gpu_memory(),
                host=l.host_memory(),
            ),
        )
        print(now(), label, flush=True)
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            s.bind((l.HOST, l.PORT))
        phase = ["load"]
        stop = threading.Event()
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
                tuned.trim_after_load(proc)
                l.write_json(
                    d / "ready.json", dict(utc=now(), seconds=time.monotonic() - start)
                )
                l.write_json(
                    d / "placement.json", placement(d / "server.log", label[0])
                )
                ids = l.api(
                    "tokenize", dict(content=e.content(e.ref, 1), add_special=False)
                )["tokens"][:192]
                if label == "P1":
                    l.write_json(root / "target.json", ids)
                assert len(ids) == 192 and ids == e.read(root / "target.json")
                for name in names:
                    force = name.startswith("fixed")
                    payload = fixed(ids) if force else chat(name)
                    phase[0] = name
                    when = now()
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
                    elif name != "warmup":
                        assert r["choices"][0]["logprobs"]["content"]
            except HTTPError as exc:
                print(exc.read()[:500])
                raise
            finally:
                stop.set()
                if proc.poll() is None:
                    proc.terminate()
                monitor.join()
                e.process = None


if __name__ == "__main__" and "--pilot" not in sys.argv:
    run()
