"""Compare completed launches, checking raw timings, settings and content."""
import json, hashlib, sys, statistics as st
from pathlib import Path


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def load(d):
    rows = read(d / "results.json")
    assert len(rows) == 6
    samples = []
    for r in rows:
        x = read(d / (r["name"] + ".json"))
        y = x["reply"]
        assert (
            not y["timings"]["cache_n"] and y["choices"][0]["finish_reason"] == "stop"
        )
        assert (
            y["timings"]["predicted_per_second"] == r["tps"]
            and x["wall"] == r["seconds"]
        )
        assert (
            hashlib.sha256(y["choices"][0]["message"]["content"].encode()).hexdigest()
            == r["sha"]
        )
        samples.append(x)
    print(
        d.name,
        "mean t/s",
        round(st.mean(r["tps"] for r in rows), 3),
        "total seconds",
        round(sum(r["seconds"] for r in rows), 3),
        "generated",
        sum(r["tokens"] for r in rows),
        "min post-request free MiB",
        [min(int(x["gpu"][i]["memory.free"]) for x in samples) for i in range(2)],
    )
    return rows, samples


for a, b in zip(sys.argv[1::2], sys.argv[2::2]):
    args1, args2 = [read(Path(f) / "start.json")["args"] for f in (a, b)]

    def settings(args):
        return args[: args.index("--fit")] + args[args.index("-fa") :]

    assert settings(args1) == settings(args2)
    print(
        "placements",
        *[args[args.index("--fit") : args.index("-fa")] for args in (args1, args2)]
    )
    v, x = load(Path(a))
    w, y = load(Path(b))
    assert [r["payload"] for r in x] == [r["payload"] for r in y]
    same = [(r, s) for r, s in zip(v, w) if r["sha"] == s["sha"]]
    print("different", [r["name"] for r, s in zip(v, w) if r["sha"] != s["sha"]])
    for group in [list(zip(v, w)), same]:
        totals = [sum(i[j]["seconds"] for i in group) for j in (0, 1)]
        speed = [st.mean(i[j]["tps"] for i in group) for j in (0, 1)]
        print(
            len(group),
            "tasks",
            totals,
            "time saved %",
            100 * (1 - totals[1] / totals[0]),
            "rate gain %",
            100 * (speed[1] / speed[0] - 1),
        )
