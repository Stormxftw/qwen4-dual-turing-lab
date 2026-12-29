"""Reconstruct rates, exact-match counts and regression evidence from HTTP records."""
from run import *
import csv


def audit(d):
    rows = []
    for name in [*c.TASKS, "schedule"]:
        x = load(d / (name + ".json"))
        old = load(ref / (name + ".json"))
        assert x["payload"] == old["payload"]
        t = x["reply"]["timings"]
        y = x["reply"]["choices"][0]
        assert not t["cache_n"] and y["finish_reason"] == "stop"
        assert (
            abs(
                t["predicted_per_second"]
                - 1000 * (t["predicted_n"] - 1) / t["predicted_ms"]
            )
            < 0.001
        )
        text = y["message"]["content"]
        exact = (
            text.encode() == old["reply"]["choices"][0]["message"]["content"].encode()
        )
        rows.append(
            (
                t["predicted_n"],
                t["predicted_ms"],
                t["predicted_per_second"],
                x["wall"],
                exact,
            )
        )
    tokens, ms, tps, wall, eq = map(list, zip(*rows))
    grade = d / "grades.json"
    hits = 0
    if grade.exists():
        grades = load(grade)
        for name in [*c.TASKS, "schedule"]:
            r = grades[name]
            match = re.search(r"(\d+)/(\d+) passed", r["output"])
            assert match and (r["returncode"] == 0) == (match[1] == match[2])
            hits += int(match[1])
    args = load(d / "start.json")["args"]
    expected = c.tuned.command()
    if d.name.endswith("-mtp13"):
        expected[
            expected.index("-ot") + 1
        ] = r"^blk\.(2[4-9]|3[0-6])\.ffn_.*_exps\.weight=CPU"
    if d.name.endswith(("-head", "-single", "-three", "-combined")):
        expected[
            expected.index("-ot") + 1
        ] = r"^blk\.(2[4-9]|3[0-4]|40)\.ffn_.*_exps\.weight=CPU"
    assert args[1 : len(expected)] == expected[1:]
    pooled = 1000 * (sum(tokens) - len(tokens)) / sum(ms)
    return dict(
        run=d.name,
        mean=st.mean(tps),
        aggregate=pooled,
        minimum=min(tps),
        maximum=max(tps),
        seconds=sum(wall),
        tokens=sum(tokens),
        exact=sum(eq),
        passed=hits if grade.exists() else "",
        eligible=hits == 52 and all(eq) and min(tps) >= 50 and pooled >= 50,
    )


if __name__ == "__main__":
    entries = [audit(p.parent) for p in sorted(root.glob("*/results.json"))]
    with (root / "comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=entries[0])
        w.writeheader()
        w.writerows(entries)
    for row in entries:
        print(row)
