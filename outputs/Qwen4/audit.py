"""Recompute Q4T-001 endpoints from raw responses and telemetry. Offline."""
import csv, json, statistics as st
import experiment as e

rows = []
for plan in sorted(e.root.glob("*/plan.json"), key=lambda p: e.read(p)["utc"]):
    d = next((plan.parent / "evidence").iterdir())
    if not (d / "runs.json").exists():
        print("Incomplete", plan)
        continue
    result = e.summary(d)
    assert result == e.read(plan.parent / "summary.json")
    assert e.read(d / "request.json") == e.read(e.ref / "request.json")
    assert e.read(d / "launch.json") == e.read(plan)["command"] + [
        "--log-verbosity",
        "5",
    ]
    runs = e.read(d / "runs.json")
    assert len(runs) == 3
    for i, r in enumerate(runs, 1):
        response = e.read(d / f"response-{i}.json")
        assert r["timings"] == response["timings"]
        t = r["timings"]
        assert t["cache_n"] == 0
        assert (
            abs(
                t["predicted_per_second"]
                - 1000 * (t["predicted_n"] - 1) / t["predicted_ms"]
            )
            < 0.0001
        )
        source = (
            e.content(d, i)
            .strip()
            .removeprefix("```javascript")
            .removesuffix("```")
            .strip()
        )
        assert source == (d / f"answer-{i}.js").read_text(encoding="utf8").strip()
        assert "8/8 passed" in r["check"]["output"]
    mem = [json.loads(line) for line in (d / "memory.jsonl").read_text().splitlines()]
    warm = [x for x in mem if x["phase"] in ("coding-2", "coding-3")]
    rows.append(
        dict(
            id=plan.parent.name,
            utc=e.read(plan)["utc"],
            trim=e.read(plan).get("trim_once", False),
            startup=e.read(d / "ready.json")["seconds"],
            first_s=runs[0]["seconds"],
            first_tps=result["decode"][0],
            warm1=result["decode"][1],
            warm2=result["decode"][2],
            mean_tps=result["warm"],
            warm_s=result["wall"],
            ws_GiB=result["ws"],
            min_free_GiB=result["free"],
            median_private_GiB=st.median(x["private"] for x in warm) / 2**30,
            pages_in_s=result["pages"],
            samples=result["samples"],
            exact=sum(result["exact"]),
            passed=sum(result["checks"]),
            peak_2070_MiB=max(int(x["gpus"][0]["memory.used"]) for x in warm),
            peak_2080_MiB=max(int(x["gpus"][1]["memory.used"]) for x in warm),
        )
    )
with (e.root / "results.csv").open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
print(len(rows), "completed trials reconstructed")
for path in e.root.glob("launcher-*/check.json"):
    data = e.read(path)["requests"]
    assert len(data) == 8
    for item in data:
        i = item["i"]
        response = e.read(path.parent / f"response-{i}.json")
        assert response["timings"]["cache_n"] == 0
        assert response["timings"]["predicted_per_second"] == item["tps"]
        assert e.content(path.parent, i) == e.content(e.ref, 1)
    print(
        path.parent.name,
        "warm launcher mean",
        st.mean(x["tps"] for x in data[1:]),
        "min free",
        min(x["free_GiB"] for x in data),
    )
for label in sorted({r["id"][0] for r in rows}):
    group = [r for r in rows if r["id"].startswith(label)]
    print(
        label,
        len(group),
        {
            field: round(st.mean(x[field] for x in group), 4)
            for field in (
                "mean_tps",
                "warm_s",
                "ws_GiB",
                "min_free_GiB",
                "median_private_GiB",
            )
        },
    )
