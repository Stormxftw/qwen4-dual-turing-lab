"""Offline reconstruction of Q4T-006. No timed code or model inference."""
import csv, json, sys, hashlib, math, itertools, statistics as st
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np

if not __debug__:
    raise RuntimeError("Enable assertions")
root = Path(sys.argv[1])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(name):
    return json.loads((root / name).read_text())


def rows(name):
    with (root / name).open() as f:
        return list(csv.DictReader(f))


def save(name, data):
    with (root / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)


design = load("design.json")
assert design["detected"] == ["ggml-cpu-haswell.dll"]
for name, digest in design["sha256"].items():
    path = Path(name)
    if name.endswith(".dll"):
        path = Path("../../../work/runtime/b13743-cuda12.4") / name
    if name == "backend.py":
        path = Path("../Q4T-005") / name
    assert sha(path.read_bytes()) == digest, path
rng = np.random.default_rng(405)
x = rng.standard_normal(2048).astype("f")
ids = rng.permutation(256).astype("i").reshape(32, 8)
threads = [1, 2, 4, 6, 8]
pairs = [(0, 2), (1, 3), (4, 6), (5, 7)]
formats = {21: "IQ3_S", 23: "IQ4_XS"}
regimes = ["repeat", "rotate"]
vals = defaultdict(list)
outputs = defaultdict(set)
errors = defaultdict(list)
first = load("1/inputs.json")
meta = first["metadata"]
for i, j in pairs:
    a, b = meta[i], meta[j]
    assert (
        a["dtype"] == 21
        and b["dtype"] == 23
        and b["layer"] == a["layer"]
        and a["kind"] == b["kind"]
    )
for p in [1, 2]:
    data = load(f"{p}/inputs.json")
    assert data["x"] == sha(x) and data["ids"] == ids.tolist()
    assert (
        data["metadata"] == meta
        and data["weights"] == first["weights"]
        and len(set(data["weights"])) == 8
    )
    checks = rows(f"{p}/validation.csv")
    assert len(checks) == 5 * 8 * 32
    seen = set()
    for r in checks:
        n, k, j = [int(r[v]) for v in ("threads", "tensor", "route")]
        assert (
            int(r["process"]) == p and n in threads and k in range(8) and j in range(32)
        )
        seen.add((n, k, j))
        rel, err, ideal = [
            float(r[v]) for v in ("relative_L2", "max_abs", "input_relative_L2")
        ]
        assert 0 <= rel <= 1e-5 and 0 <= err <= 1e-4 and math.isfinite(ideal)
        outputs[k, j].add(r["sha256"])
        errors[meta[k]["dtype"]].append((rel, err, ideal))
    assert len(seen) == len(checks)
    timing = rows(f"{p}/times.csv")
    assert len(timing) == 5 * 2 * 4 * 8 * 32
    seq = iter(timing)
    for n in threads[:: 1 if p == 1 else -1]:
        for rd in range(4):
            for regime in regimes[:: 1 if (p + rd) % 2 else -1]:
                for pos in range(4):
                    pair = (pos + rd + p - 1) % 4
                    for order, k in enumerate(
                        pairs[pair][:: 1 if (p + rd + pair) % 2 else -1]
                    ):
                        times = []
                        for j in range(32):
                            r = next(seq)
                            assert r["regime"] == regime
                            assert [
                                int(r[field])
                                for field in [
                                    "process",
                                    "threads",
                                    "round",
                                    "pair",
                                    "position",
                                    "tensor",
                                    "call",
                                    "route",
                                ]
                            ] == [
                                p,
                                n,
                                rd,
                                pair,
                                order,
                                k,
                                j,
                                j if regime == "rotate" else 0,
                            ]
                            assert int(r["ns"]) > 0
                            times.append(int(r["ns"]) / 1000)
                        vals[p, n, regime, k].append(st.mean(times))
assert all(
    m["shape"] == [2048, 512, 256, 1]
    and m["size"] == {21: 110, 23: 136}[m["dtype"]] * 2**20
    for m in meta
)
print("Validation hashes per expert group", Counter(map(len, outputs.values())))
for typ, records in errors.items():
    print(
        formats[typ],
        len(records),
        "max rel, max abs, median activation rel",
        max(x[0] for x in records),
        max(x[1] for x in records),
        st.median(x[2] for x in records),
    )
table = []
detail = []
for p, n, r in itertools.product([1, 2], threads, regimes):
    samples = [[v for pair in pairs for v in vals[p, n, r, pair[i]]] for i in (0, 1)]
    a, b = map(st.median, samples)
    wins = 0
    for pair in pairs:
        x, y = [st.median(vals[p, n, r, k]) for k in pair]
        wins += y < x
        detail.append(
            dict(
                process=p,
                threads=n,
                regime=r,
                iq3=meta[pair[0]]["name"],
                iq4=meta[pair[1]]["name"],
                iq3_us=x,
                iq4_us=y,
                speed_ratio=x / y,
            )
        )
    table.append(
        dict(
            process=p,
            threads=n,
            regime=r,
            iq3_us=a,
            iq4_us=b,
            speed_ratio=a / b,
            latency_reduction_pct=100 * (1 - b / a),
            iq3_effective_GBs=110 * 2**20 / 32 / a / 1000,
            iq4_effective_GBs=136 * 2**20 / 32 / b / 1000,
            iq4_pair_wins=wins,
        )
    )
save("summary.csv", table)
save("paired.csv", detail)
for item in table:
    print(
        item["process"],
        item["threads"],
        item["regime"],
        *[
            round(item[s], 3)
            for s in [
                "iq3_us",
                "iq4_us",
                "speed_ratio",
                "latency_reduction_pct",
                "iq3_effective_GBs",
                "iq4_effective_GBs",
                "iq4_pair_wins",
            ]
        ],
    )
print(
    "Primary decision",
    all(
        row["speed_ratio"] > 1 and row["iq4_pair_wins"] >= 3
        for row in table
        if row["threads"] == 6 and row["regime"] == "rotate"
    ),
)

from fetch import source, store, sha as filehash

enc = json.loads(Path("encoded.json").read_text())
assert enc["meta"] == meta and first["weights"] == [m["sha256"] for m in meta]
assert first["x"] == enc["x"] and enc["imatrix"] == sha(np.ones(2048, dtype="f"))
assert filehash(store / "matched.bin") == enc["sha256"]
assert (
    filehash(source)
    == json.loads(Path("source.json").read_text())["asset"]["lfs"]["sha256"]
)
assert filehash(Path("bf16-products.npy")) == enc["reference"]
assert filehash(Path("reconstruction.csv")) == enc["errors"]
actual = np.load(root / "1/actual.npy")
assert np.array_equal(actual, np.load(root / "2/actual.npy"))
assert len(outputs) == 256
for (k, j), hashes in outputs.items():
    assert hashes == {sha(actual[k, ids[j]])}
ref = np.load("bf16-products.npy")
with source.open("rb") as f:
    length = int.from_bytes(f.read(8), "little")
    header = json.loads(f.read(length))
assert header == json.loads(Path("header.json").read_text())
with open("reconstruction.csv") as f:
    records = list(csv.DictReader(f))
assert len(records) == 1024
vec = np.random.default_rng(405).standard_normal(2048).astype("f")
assert sha(vec) == first["x"]
scores = []
for k, m in enumerate(meta):
    l, t = m["layer"], m["kind"]
    h = header[f"model.language_model.layers.{l}.mlp.experts.gate_up_proj"]
    v = ref[2 * (l - 23) + int(t == "up")]
    subset = [r for r in records if int(r["layer"]) == l and r["kind"] == t]
    assert [int(r["expert"]) for r in subset] == list(range(256))
    if m["dtype"] == 21:
        raw = np.memmap(
            source,
            dtype="<u2",
            mode="r",
            offset=8 + length + h["data_offsets"][0],
            shape=(256, 2, 512, 2048),
        )
        for i, r in enumerate(subset):
            w = (raw[i, int(t == "up")].astype("<u4") * 65536).view("<f4")
            assert sha(w) == r["float32_hash"]
            assert np.allclose(
                (w.astype("d") * vec).sum(axis=1), v[i], atol=1e-10, rtol=1e-10
            )
    fmt = formats[m["dtype"]]
    prefix = fmt[:3].lower()

    def total(col):
        return math.fsum(float(r[col]) for r in subset)

    assert math.isclose(total("y_ss"), np.sum(v * v))
    scores.append(
        dict(
            tensor=f"{l}.{t}",
            format=fmt,
            w2=total("w_ss"),
            y2=total("y_ss"),
            dw2=total(prefix + "_w_sse"),
            dy2=total(prefix + "_y_sse"),
            actual_dy2=float(np.sum((actual[k] - v) ** 2)),
        )
    )
for fmt in formats.values():
    scores.append(
        dict(
            tensor="pooled",
            format=fmt,
            **{
                key: math.fsum(a[key] for a in scores if a["format"] == fmt)
                for key in ["w2", "y2", "dw2", "dy2", "actual_dy2"]
            },
        )
    )
for a in scores:
    for key, num, den in [
        ("weight", "dw2", "w2"),
        ("projection", "dy2", "y2"),
        ("runtime", "actual_dy2", "y2"),
    ]:
        a[key] = math.sqrt(a[num] / a[den])
    print(
        a["tensor"],
        a["format"],
        *[round(100 * a[key], 4) for key in ("weight", "projection", "runtime")],
    )
save("accuracy.csv", scores)
print(
    "Accuracy decision",
    all(
        scores[j][key] < scores[i][key]
        for i, j in pairs
        for key in ("weight", "runtime")
    ),
)
for reg in regimes:
    a, b = [
        st.mean(r[key] for r in table if r["threads"] == 6 and r["regime"] == reg)
        for key in ("iq3_us", "iq4_us")
    ]
    print(reg, a, b, a / b, 100 * (1 - b / a))
