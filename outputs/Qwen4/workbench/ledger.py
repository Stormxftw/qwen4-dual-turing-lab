from pathlib import Path
import json, hashlib, csv, sys

d = Path(sys.argv[1])


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


rows = []
for action in sorted(d.glob("turn-*/tool.json")):
    event = read(action)
    reply = read(action.parent / "response.json")
    t = reply["timings"]
    rows.append(
        dict(
            turn=action.parent.name,
            action=event["action"],
            status=event["status"],
            prompt=t["prompt_n"],
            tokens=t["predicted_n"],
            tps=t["predicted_per_second"],
            seconds=event["seconds"],
            finish=reply["choices"][0]["finish_reason"],
        )
    )
with (d / "ledger.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
assert all(sha(d / "app" / n) == h for n, h in event["hashes"].items())
print(
    len(rows),
    sum(r["tokens"] for r in rows),
    sum(r["prompt"] for r in rows),
    round(sum(r["seconds"] for r in rows), 2),
)
for row in rows:
    print(row["turn"], row["action"], row["status"], row["tokens"])
