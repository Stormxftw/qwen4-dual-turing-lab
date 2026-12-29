"""Offline checks and descriptive paired contrasts for Q4T-004."""
import csv, json, math, re, sys
from pathlib import Path
from statistics import mean, median
import crossover as c

root = Path(sys.argv[1])
read = c.e.read
design = read(root / "design.json")
assert design["order"] == c.order
for p in c.files():
    assert c.q.sha(p) == design["sha256"][p.name], p
for p in c.files()[:4]:
    assert c.q.sha(root / p.name) == design["sha256"][p.name]
ids = read(root / "target.json")
assert len(ids) == 192
rows = {}


def save(name, data):
    with (root / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


for label in c.order:
    g = label[0]
    d = root / label
    plan = read(d / "plan.json")
    assert plan["command"] == c.command(g)
    loc = c.placement(d / "server.log", g)
    assert read(d / "placement.json") == json.loads(json.dumps(loc))
    assert loc["MiB"] == (4784 if g in "AB" else 4992)
    assert [x[0] for x in loc["gpu"]] == ["CUDA0", "CUDA1"]
    attn = re.findall(
        r"loading tensor blk\.(\d+)\.attn_q\.weight",
        (d / "server.log").read_text(encoding="utf8", errors="replace"),
    )
    assert {int(i) for i in attn if 16 <= int(i) < 32} == {19, 23, 27, 31}
    warm = read(d / "warmup.json")
    assert (
        warm["request"] == c.q.chat("warmup")
        and warm["response"]["timings"]["cache_n"] == 0
    )
    msg = warm["response"]["choices"][0]["message"]["content"]
    rates = []
    for n in (1, 2):
        x = read(d / f"fixed{n}.json")
        assert x["request"] == c.q.fixed(ids)
        r = x["response"]
        t = r["timings"]
        assert (
            r["tokens"] == ids
            and t["predicted_n"] == 192
            and t["prompt_n"] == 13
            and t["cache_n"] == 0
        )
        rate = 191000 / t["predicted_ms"]
        assert math.isclose(rate, t["predicted_per_second"], rel_tol=1e-6)
        rates.append(rate)
    data = [json.loads(s) for s in (d / "memory.jsonl").read_text().splitlines()]
    w = [s for s in data if s["phase"] in ("fixed1", "fixed2")]
    assert {s["phase"] for s in w} == {"fixed1", "fixed2"}
    assert all("gpus" in s and "pages_in_s" in s and "ws" in s for s in w)
    row = dict(
        launch=label,
        utc=plan["utc"],
        cpu_MiB=loc["MiB"],
        gpu0_MiB=float(loc["gpu"][0][1]),
        gpu1_MiB=float(loc["gpu"][1][1]),
        fixed1=rates[0],
        fixed2=rates[1],
        mean_tps=mean(rates),
        warmup_exact=msg == c.e.content(c.e.ref, 1),
        warmup_sha=c.e.digest(msg),
        samples=len(w),
        median_ws_GiB=median(s["ws"] for s in w) / 2**30,
        min_free_GiB=min(s["host"]["available_physical_bytes"] for s in w) / 2**30,
        median_commit_GiB=median(s["private"] for s in w) / 2**30,
        pages_in_s=mean(s["pages_in_s"] for s in w),
    )
    for i in [0, 1]:
        for metric in ["clocks.sm", "clocks.mem", "utilization.gpu", "temperature.gpu"]:
            row[f"gpu{i}_{metric}"] = median(float(s["gpus"][i][metric]) for s in w)
    rows[label] = row
for pair in ("AB", "CD"):
    for field in ("cpu_MiB", "gpu0_MiB", "gpu1_MiB"):
        assert len({v[field] for k, v in rows.items() if k[0] in pair}) == 1
save("launches.csv", list(rows.values()))
out = []
for n in "12":
    delta = {
        a + b: 100 * (rows[b + n]["mean_tps"] / rows[a + n]["mean_tps"] - 1)
        for a, b in ("AB", "BC", "CD")
    }
    threshold = max(abs(delta["AB"]), abs(delta["CD"]))
    out.append(
        dict(
            traversal=n,
            **delta,
            max_absolute_within=threshold,
            margin_pp=delta["BC"] - threshold,
            passes=delta["BC"] > threshold,
        )
    )
save("contrasts.csv", out)
print("Launch means", {k: round(v["mean_tps"], 3) for k, v in rows.items()})
print(
    "Group means",
    {g: round(mean(rows[g + n]["mean_tps"] for n in "12"), 4) for g in "ABCD"},
)
print("Warm-up matches", sum(x["warmup_exact"] for x in rows.values()))
for x in out:
    print(x)
print("Directional criterion", all(x["passes"] for x in out))
