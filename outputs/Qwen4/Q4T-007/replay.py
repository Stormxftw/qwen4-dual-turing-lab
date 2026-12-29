import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import sys, csv, time, ctypes as C, json, hashlib, subprocess
from pathlib import Path
import numpy as np

sys.path.insert(0, "../Q4T-005")
import backend as b

sys.path.insert(0, "../Q4T-006")
from fetch import source, store, sha

if not __debug__:
    raise RuntimeError("Assertions required")
enc = json.loads(Path("../Q4T-006/encoded.json").read_text())
meta = enc["meta"]
pairs = [(0, 2), (1, 3), (4, 6), (5, 7)]
tr = dict(np.load("trace.npz"))
assert tr["tokens"].tolist() == json.loads(
    Path("../Q4T-003/run-20261228T174808Z/target.json").read_text()
)


def paths(l):
    return [
        (x.ctypes.data, r.ctypes.data) for x, r in zip(tr[f"{l}_x"], tr[f"{l}_ids"])
    ]


def call(g, x, r):
    C.memmove(g.x, x, 8192)
    C.memmove(g.ids, r, 32)
    start = time.perf_counter_ns()
    rc = b.compute(g.backend, g.graph)
    dt = time.perf_counter_ns() - start
    assert rc == 0
    return dt


def replay(g):
    out = np.empty((192, 8, 512), "f")
    for i, (x, r) in enumerate(paths(g.meta["layer"])):
        call(g, x, r)
        C.memmove(out[i].ctypes.data, g.y, 16384)
    assert np.isfinite(out).all()
    return out


def native(d, backend):
    for m in b.metadata():
        l = m["layer"]
        if l not in [23, 24]:
            continue
        g = b.Graph(backend, m)
        y = replay(g)
        ref = tr[f"{l}_{m['kind']}"].astype("d")
        err = np.linalg.norm(y - ref, axis=(1, 2)) / np.linalg.norm(ref, axis=(1, 2))
        print(m["name"], err.max(), flush=True)
        np.save(d / (m["name"] + ".npy"), y)
        assert err.max() <= 1e-5
        g.close()


def run(d, p, backend):
    b.model = store / "matched.bin"
    graphs = [b.Graph(backend, m) for m in meta]
    for g, m in zip(graphs, meta):
        assert (
            hashlib.sha256((C.c_byte * m["size"]).from_address(g.w)).hexdigest()
            == m["sha256"]
        )
    routes = [paths(m["layer"]) for m in meta]
    np.save(d / f"outputs{p}.npy", np.stack([replay(g) for g in graphs]))
    with (d / f"time{p}.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["round", "pair", "position", "tensor", "step", "ns"])
        for rd in range(4):
            for pos in range(4):
                pair = (pos + rd + p - 1) % 4
                for j, k in enumerate(pairs[pair][:: 1 if (p + rd + pair) % 2 else -1]):
                    for x, r in routes[k]:
                        call(graphs[k], x, r)
                    ns = [call(graphs[k], x, r) for x, r in routes[k]]
                    w.writerows((rd, pair, j, k, i, v) for i, v in enumerate(ns))
            print(time.time(), p, rd, flush=True)
    for g in graphs:
        g.close()


if __name__ == "__main__":
    if len(sys.argv) == 1:
        d = Path(time.strftime("run-%Y%m%dT%H%M%SZ", time.gmtime()))
        d.mkdir()
        assert sha(store / "matched.bin") == enc["sha256"]
        files = [
            Path(x)
            for x in [
                "trace.npz",
                "capture.py",
                "protocol.md",
                "replay.py",
                "../Q4T-005/backend.py",
                "../Q4T-006/encoded.json",
            ]
        ] + [
            b.runtime / x
            for x in [
                b.cpu_name,
                "ggml-base.dll",
                "llama.dll",
                "ggml-cuda.dll",
                "libomp.dll",
            ]
        ]
        (d / "design.json").write_text(
            json.dumps(
                dict(
                    python=sys.version,
                    numpy=np.__version__,
                    hashes={str(f): sha(f) for f in files},
                ),
                indent=2,
            )
        )
        for p in range(3):
            subprocess.run(
                [sys.executable, "-B", "replay.py", str(d), str(p)], check=True
            )
    else:
        d, p = Path(sys.argv[1]), int(sys.argv[2])
        backend = b.require(b.init())
        b.threads(backend, 6)
        if p:
            run(d, p, backend)
        else:
            native(d, backend)
        b.api("ggml_backend_free", None, b.P)(backend)
