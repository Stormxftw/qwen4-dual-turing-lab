import csv, json, sys, statistics as st
from pathlib import Path
import numpy as np

sys.path.insert(0, "../Q4T-006")
from fetch import sha, source, store

if not __debug__:
    raise RuntimeError("Enable assertions")
d = Path(sys.argv[1])


def read(p):
    return json.loads(Path(p).read_text())


def save(name, rows):
    with (d / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


for f, h in read(d / "design.json")["hashes"].items():
    assert sha(Path(f)) == h
enc = read("../Q4T-006/encoded.json")
meta = enc["meta"]
assert sha(source) == read("../Q4T-006/source.json")["asset"]["lfs"]["sha256"]
assert sha(store / "matched.bin") == enc["sha256"]
tr = dict(np.load("trace.npz"))
assert tr["tokens"].tolist() == read("../Q4T-003/run-20261228T174808Z/target.json")
out = np.load(d / "outputs1.npy")
assert (
    np.array_equal(out, np.load(d / "outputs2.npy"))
    and out.shape == (8, 192, 8, 512)
    and np.isfinite(out).all()
)
pairs = [(0, 2), (1, 3), (4, 6), (5, 7)]
scores = []
with source.open("rb") as f:
    n = int.from_bytes(f.read(8), "little")
    header = json.loads(f.read(n))
for l in [23, 24]:
    ids, x = tr[f"{l}_ids"], tr[f"{l}_x"]
    assert ids.shape == (192, 8) and x.shape == (192, 2048) and np.isfinite(x).all()
    assert ids.min() >= 0 and ids.max() < 256 and all(len(set(r)) == 8 for r in ids)
    print(
        l,
        "distinct experts",
        len(np.unique(ids)),
        "mean adjacent overlap",
        np.mean([len(set(a) & set(b)) for a, b in zip(ids, ids[1:])]),
    )
    h = header[f"model.language_model.layers.{l}.mlp.experts.gate_up_proj"]
    assert h["shape"] == [256, 1024, 2048] and h["dtype"] == "BF16"
    raw = np.memmap(
        source,
        dtype="<u2",
        mode="r",
        offset=8 + n + h["data_offsets"][0],
        shape=(256, 2, 512, 2048),
    )
    for j, kind in enumerate(["gate", "up"]):
        native = tr[f"{l}_{kind}"].astype("d")
        replay = np.load(d / f"blk.{l}.ffn_{kind}_exps.weight.npy")
        err = np.linalg.norm(replay - native, axis=(1, 2)) / np.linalg.norm(
            native, axis=(1, 2)
        )
        assert err.max() <= 1e-5
        print(l, kind, "native max", err.max(), flush=True)
        ref = np.full_like(native, np.nan)
        for e in np.unique(ids):
            i, s = np.where(ids == e)
            a = (raw[e, j].astype("<u4") << 16).view("<f4")
            ref[i, s] = np.einsum("ij,kj->ki", a, x[i], dtype=np.float64)
        assert np.isfinite(ref).all()
        np.save(d / f"ref{l}_{kind}.npy", ref)
        for k, m in enumerate(meta):
            if (m["layer"], m["kind"]) != (l, kind):
                continue
            scores.append(
                dict(
                    tensor=k,
                    layer=l,
                    kind=kind,
                    dtype=m["dtype"],
                    residual=np.sum((out[k] - ref) ** 2),
                    norm=np.sum(ref**2),
                )
            )
scores.sort(key=lambda r: r["tensor"])
for a in scores:
    a["relative"] = np.sqrt(a["residual"] / a["norm"])
save("accuracy.csv", scores)
for t in [21, 23]:
    v = [r for r in scores if r["dtype"] == t]
    print(
        t, "pooled", np.sqrt(sum(a["residual"] for a in v) / sum(a["norm"] for a in v))
    )
print("Fidelity", all(scores[i]["relative"] > scores[j]["relative"] for i, j in pairs))
summary = []
detail = []
for p in [1, 2]:
    with (d / f"time{p}.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 4 * 8 * 192
    it = iter(rows)
    v = [[] for _ in meta]
    for rd in range(4):
        for pos in range(4):
            a = (pos + rd + p - 1) % 4
            for j, k in enumerate(pairs[a][:: 1 if (p + rd + a) % 2 else -1]):
                values = []
                for step in range(192):
                    row = next(it)
                    assert (
                        list(map(int, list(row.values())[:-1])) == [rd, a, j, k, step]
                        and int(row["ns"]) > 0
                    )
                    values.append(int(row["ns"]) / 1000)
                v[k].append(st.mean(values))
    for i, j in pairs:
        assert (
            meta[i]["layer"] == meta[j]["layer"]
            and meta[i]["kind"] == meta[j]["kind"]
            and meta[i]["dtype"] == 21
            and meta[j]["dtype"] == 23
        )
        detail.append(
            dict(
                process=p,
                layer=meta[i]["layer"],
                kind=meta[i]["kind"],
                iq3=st.median(v[i]),
                iq4=st.median(v[j]),
            )
        )
    a, b = [st.median([x for pair in pairs for x in v[pair[j]]]) for j in (0, 1)]
    wins = sum(st.median(v[j]) < st.median(v[i]) for i, j in pairs)
    summary.append(
        dict(
            process=p, iq3=a, iq4=b, ratio=a / b, reduction=100 * (1 - b / a), wins=wins
        )
    )
    print(summary[-1])
save("paired.csv", detail)
save("summary.csv", summary)
a, b = [st.mean(r[k] for r in summary) for k in ["iq3", "iq4"]]
print("combined", a, b, a / b, 100 * (1 - b / a))
print("Latency", all(r["wins"] >= 3 and r["ratio"] > 1 for r in summary))
