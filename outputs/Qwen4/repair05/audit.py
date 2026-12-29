"""Reconstruct all model edits, verify controller files, tally independent checks."""
from agent import read, sha, apply, here
from pathlib import Path
import json, csv, sys

d = Path(sys.argv[1])


def load(p):
    return json.loads(p.read_text(encoding="utf8"))


design = load(d / "design.json")
assert all(sha(read(n)) == h for n, h in design["hashes"].items())
from grade import seed_files
files = seed_files()
rows = []
for log in sorted(d.glob("turn-*/tool.json")):
    t = log.parent
    event = load(log)
    req = load(t / "request.json")
    assert [m["role"] for m in req["messages"]] == ["system", "user"]
    assert req["messages"][0]["content"] == design["system"]
    rep = load(t / "response.json")
    choice = rep["choices"][0]
    if event["status"] == "ok" and event["action"].split()[0].upper() in (
        "WRITE",
        "APPEND",
        "PATCH",
        "REPLACE",
    ):
        msg, changed = apply(files, choice["message"]["content"])
        if changed:
            assert files[changed].encode() == (t / changed).read_bytes()
    assert {k: sha(v) for k, v in files.items()} == event["hashes"]
    m = rep["timings"]
    rows.append(
        dict(
            turn=t.name,
            action=event["action"],
            status=event["status"],
            prompt=m["prompt_n"],
            generated=m["predicted_n"],
            combined=m["prompt_n"] + m["predicted_n"],
            prefill_ms=m["prompt_ms"],
            decode_ms=m["predicted_ms"],
            elapsed=event["seconds"],
            finish=choice["finish_reason"],
            browser=(event.get("browser") or {}).get("passed"),
        )
    )
end = load(d / "end.json")
assert end["turns"] == len(rows) and end["hashes"] == event["hashes"]
assert {
    p.name: sha(p.read_text(encoding="utf8")) for p in (d / "app").iterdir()
} == end["hashes"]
with (d / "ledger.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(end["reason"], len(rows), "turns. Source and controller verified.")
print(
    {
        k: sum(r[k] for r in rows)
        for k in ["prompt", "generated", "elapsed", "prefill_ms", "decode_ms"]
    },
    "peak",
    max(r["combined"] for r in rows),
)
for p in sorted(d.glob("hidden*.json")):
    a = load(p)
    items = [v for group in a["results"] if group for v in group]
    print(
        p.name,
        sum(v["ok"] for v in items),
        len(items),
        "errors",
        a["errors"],
        "failed",
        [v["what"] for v in items if not v["ok"]],
    )
