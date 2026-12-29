"""Grade with --grade once. Without it, rederive measurements offline."""
import csv, re, json, sys, subprocess, math
from pathlib import Path
from statistics import mean, median
from run import e, l, tuned, sha, HERE
from cases import TASKS, prompt, tests

root = Path(sys.argv[1])
grade = "--grade" in sys.argv
design = e.read(root / "design.json")
checks = root / "checks"
checks.mkdir(exist_ok=True)
for p in (
    [HERE / f for f in ["protocol.md", "cases.py", "run.py"]]
    + [HERE.parent / f for f in ["baseline.py", "experiment.py", "tuned.py"]]
    + [
        HERE.parent.parent / "Arete-Baseline.py",
        l.SERVER,
        l.WORK / "qwen-assets.json",
        e.ref / "request.json",
    ]
):
    assert sha(p) == design["sha256"][p.name], p
if grade:
    assert (
        subprocess.check_output(
            ["docker", "image", "inspect", "--format", "{{.Id}}", l.DOCKER_IMAGE],
            text=True,
        ).strip()
        == design["docker"]
    )


def check(name, source):
    key = name + "-" + e.digest(source)
    path = checks / (key + ".json")
    l.TESTS = tests(name)
    if grade and not path.exists():
        (checks / (key + ".js")).write_text(source, encoding="utf8")
        data = l.check_code(source)
        if data["returncode"] in (125, 126, 127):
            raise RuntimeError(data)
        l.write_json(
            path, dict(result=data, tests=e.digest(l.TESTS), code=e.digest(source))
        )
    data = e.read(path)
    assert data["tests"] == e.digest(l.TESTS) and data["code"] == e.digest(
        source
    ) == e.digest((checks / (key + ".js")).read_text(encoding="utf8"))
    r = data["result"]
    count = len(TASKS[name][1])
    m = re.fullmatch(r"(\d+)/" + str(count) + " passed", r["output"].strip())
    hits = int(m[1]) if m else 0
    return hits, count, r["returncode"] == 0 and hits == count


def save(name, rows):
    with (root / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


requests = []
launches = []
texts = {}
assert design["order"] == ["A1", "E1", "E2", "A2"]
for label in design["order"]:
    d = root / label
    plan = e.read(d / "plan.json")
    trim = label.startswith("E")
    assert plan["trim"] == trim and plan["command"] == (
        tuned.command() if trim else e.b.command()
    ) + ["--log-verbosity", "5"]
    order = list(TASKS)
    if label.endswith("2"):
        order.reverse()
    assert plan["order"] == ["warmup"] + order
    for name in plan["order"]:
        record = e.read(d / (name + ".json"))
        req = e.read(e.ref / "request.json")
        if name != "warmup":
            req["messages"][0]["content"] = prompt(name)
        assert req == record["request"]
        reply = record["response"]
        t = reply["timings"]
        assert math.isclose(
            t["predicted_per_second"],
            1000 * (t["predicted_n"] - 1) / t["predicted_ms"],
            rel_tol=1e-6,
        )
        choice = reply["choices"][0]
        text = choice["message"]["content"]
        texts[label, name] = text
        if name == "warmup":
            continue
        fenced = re.fullmatch(
            r"\s*```(?:js|javascript)?\s*\n(.*?)\n```\s*", text, re.DOTALL
        )
        hits, count, ok = check(name, (fenced[1] if fenced else text).strip())
        requests.append(
            dict(
                launch=label,
                task=name,
                prompt=t["prompt_n"],
                cached=t["cache_n"],
                generated=t["predicted_n"],
                tps=t["predicted_per_second"],
                seconds=record["seconds"],
                stop=choice["finish_reason"],
                hits=hits,
                cases=count,
                passed=ok,
                sha256=e.digest(text),
            )
        )
    rows = requests[-5:]
    samples = [json.loads(s) for s in (d / "memory.jsonl").read_text().splitlines()]
    w = [x for x in samples if x["phase"] in TASKS]
    assert set(x["phase"] for x in w) == set(TASKS)
    launches.append(
        dict(
            launch=label,
            tps=mean(x["tps"] for x in rows),
            wall=mean(x["seconds"] for x in rows),
            ws=median(x["ws"] for x in w) / 2**30,
            free=min(x["host"]["available_physical_bytes"] for x in w) / 2**30,
            private=median(x["private"] for x in w) / 2**30,
            pages=mean(x["pages_in_s"] for x in w),
            samples=len(w),
            ready=e.read(d / "ready.json")["seconds"],
            warmup=e.read(d / "warmup.json")["seconds"],
        )
    )
for r in requests:
    pair = r["launch"][1]
    r["equal"] = texts["A" + pair, r["task"]] == texts["E" + pair, r["task"]]
save("requests.csv", requests)
save("launches.csv", launches)
for row in launches:
    print(row)
for i in "12":
    a, b = [next(x for x in launches if x["launch"] == k + i) for k in "AE"]
    quality = all(
        r["equal"] and r["passed"] and r["stop"] == "stop" and not r["cached"]
        for r in requests
        if r["launch"][1] == i
    )
    print(
        i,
        "speed",
        b["tps"] > max(40, a["tps"]),
        "memory",
        a["ws"] - b["ws"] >= 1 and b["free"] - a["free"] >= 1,
        "quality",
        quality,
    )


# Post-hoc diagnostics. These do not replace the full-content gate.
def stripped(s):
    m = re.fullmatch(r"\s*```(?:js|javascript)?\s*\n(.*?)\n```\s*", s, re.DOTALL)
    return (m[1] if m else s).strip()


pairs = []
for i in "12":
    for name in TASKS:
        a, b = [texts[k + i, name] for k in "AE"]
        pairs.append(
            dict(
                pair=i,
                task=name,
                raw_equal=a == b,
                source_equal=stripped(a) == stripped(b),
                stock_repeat=texts["A1", name] == texts["A2", name],
                tuned_repeat=texts["E1", name] == texts["E2", name],
            )
        )
save("pairs.csv", pairs)
for k in "AE":
    r = [x for x in requests if x["launch"][0] == k]
    print(
        k,
        mean(x["tps"] for x in r),
        mean(x["seconds"] for x in r),
        sum(x["hits"] for x in r),
        sum(x["passed"] for x in r),
        sum(x["generated"] for x in r),
        sum(x["tps"] > 40 for x in r),
    )
    for n in TASKS:
        z = [x for x in r if x["task"] == n]
        print(n, [x["hits"] for x in z], round(mean(x["tps"] for x in z), 3))
print(
    "Warm-up exact vs historical:",
    [texts[x, "warmup"] == e.content(e.ref, 1) for x in design["order"]],
)
