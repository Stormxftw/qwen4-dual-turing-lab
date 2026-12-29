"""Run one labeled condition through the unchanged Qwen4 lab harness."""
import baseline as b
import ctypes as c, json, sys, subprocess, statistics, hashlib

from datetime import datetime, timezone

l = b.lab
root = b.HERE / "study"
ref = b.HERE / "evidence" / "20261228T170025.244789Z"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def content(d, i):
    return read(d / f"response-{i}.json")["choices"][0]["message"]["content"]


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def sample(path, phase, stop):
    pdh = c.windll.pdh
    q, h = c.c_void_p(), c.c_void_p()
    valid = (
        pdh.PdhOpenQueryW(None, 0, c.byref(q)) == 0
        and pdh.PdhAddEnglishCounterW(q, r"\Memory\Pages Input/sec", 0, c.byref(h)) == 0
    )
    if valid:
        pdh.PdhCollectQueryData(q)
    with path.open("w") as f:
        while not stop.is_set():
            item = dict(
                utc=datetime.now(timezone.utc).isoformat(),
                phase=phase[0],
                host=l.host_memory(),
            )
            if valid:
                pdh.PdhCollectQueryData(q)
                val = (c.c_double * 2)()
                if not pdh.PdhGetFormattedCounterValue(h, 0x200, None, c.byref(val)):
                    item["pages_in_s"] = val[1]
            if process:
                buf = (c.c_size_t * 12)()
                if c.windll.psapi.GetProcessMemoryInfo(
                    c.c_void_p(int(process._handle)), c.byref(buf), 80
                ):
                    item.update(ws=buf[2], private=buf[9])
            try:
                item["gpus"] = l.gpu_memory()
            except Exception as e:
                item["error"] = str(e)
            print(json.dumps(item), file=f, flush=True)
            stop.wait(0.85)
    if valid:
        pdh.PdhCloseQuery(q)


def summary(d):
    runs = read(d / "runs.json")
    data = [json.loads(x) for x in (d / "memory.jsonl").read_text().splitlines()]
    w = [x for x in data if x["phase"] in ("coding-2", "coding-3")]
    return dict(
        folder=d.name,
        decode=[round(x["timings"]["predicted_per_second"], 3) for x in runs],
        warm=statistics.mean(x["timings"]["predicted_per_second"] for x in runs[1:]),
        wall=statistics.mean(x["seconds"] for x in runs[1:]),
        exact=[content(d, i) == content(ref, 1) for i in range(1, 4)],
        checks=[x["check"]["returncode"] == 0 and x["finish"] == "stop" for x in runs],
        hashes=[digest(content(d, i)) for i in range(1, 4)],
        samples=len(w),
        ws=statistics.median(x["ws"] for x in w) / 2**30,
        free=min(x["host"]["available_physical_bytes"] for x in w) / 2**30,
        pages=statistics.mean(x["pages_in_s"] for x in w if "pages_in_s" in x),
    )


process = None
original = subprocess.Popen


def launch(args, *a, **kw):
    global process
    obj = original(args, *a, **kw)
    if args[0] == str(l.SERVER):
        process = obj
    return obj


if __name__ == "__main__":
    label = sys.argv[1]
    if not label.isalnum():
        raise ValueError("Use a unique alphanumeric trial ID")
    trim = "--trim-once" in sys.argv
    if trim:
        from tuned import trim_after_load

        l.wait_ready = trim_after_load
        sys.argv.remove("--trim-once")
    args = b.command()
    if sys.argv[2:]:
        args[args.index("--fit") : args.index("-fa")] = sys.argv[2:]
    l.OUTPUTS = root / label
    l.OUTPUTS.mkdir()
    l.write_json(
        l.OUTPUTS / "plan.json",
        dict(utc=datetime.now(timezone.utc).isoformat(), command=args, trim_once=trim),
    )
    l.command = lambda: args
    l.sample_memory = sample
    subprocess.Popen = launch
    sys.argv = ["baseline.py", "benchmark"]
    status = b.main()
    d = next((l.OUTPUTS / "evidence").iterdir())
    result = summary(d)
    l.write_json(l.OUTPUTS / "summary.json", result)
    print(result)
    sys.exit(status or int(not all(result["exact"])))
