import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
import sys, hashlib, json, csv, time, ctypes as C, platform, subprocess
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
import backend as b


def stamp():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write(p, obj):
    p.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf8")


def inputs():
    rng = np.random.default_rng(405)
    return rng.standard_normal(2048).astype("f"), rng.permutation(256).astype(
        "i"
    ).reshape(32, 8)


def relative(y, ref):
    return np.linalg.norm(y - ref) / np.linalg.norm(ref)


def call(g, p):
    C.memmove(g.ids, p, 32)
    start = time.perf_counter_ns()
    rc = b.compute(g.backend, g.graph)
    dt = time.perf_counter_ns() - start
    if rc != 0:
        raise RuntimeError(f"ggml status {rc}")
    return dt


def run(index, d):
    meta = b.metadata()
    x, ids = inputs()
    routes = [row.ctypes.data for row in ids]
    regimes = {"repeat": [routes[0]] * 32, "rotate": routes}
    pairlist = [(0, 2), (1, 3), (4, 6), (5, 7)]
    for i, j in pairlist:
        assert (
            meta[i]["dtype"] == 21
            and meta[j]["dtype"] == 23
            and meta[i]["kind"] == meta[j]["kind"]
        )
        assert meta[j]["layer"] == meta[i]["layer"] + 4
    backend = b.require(b.init())
    graphs = [b.Graph(backend, m) for m in meta]
    for g in graphs:
        C.memmove(g.x, x.ctypes.data, x.nbytes)
    write(
        d / "inputs.json",
        dict(
            start=stamp(),
            metadata=meta,
            weights=[
                digest((C.c_byte * g.meta["size"]).from_address(g.w)) for g in graphs
            ],
            x=digest(x),
            ids=ids.tolist(),
            backend=b.cpu_name,
        ),
    )
    print(stamp(), "validating", index, flush=True)
    refs = [b.reference(g, ids.ravel()) for g in graphs]
    order = [1, 2, 4, 6, 8][:: 1 if index == 1 else -1]
    with (d / "times.csv").open("w", newline="") as tf, (d / "validation.csv").open(
        "w", newline=""
    ) as vf:
        timing = csv.writer(tf)
        quality = csv.writer(vf)
        timing.writerow(
            [
                "process",
                "threads",
                "regime",
                "round",
                "pair",
                "position",
                "tensor",
                "call",
                "route",
                "ns",
            ]
        )
        quality.writerow(
            [
                "process",
                "threads",
                "tensor",
                "route",
                "relative_L2",
                "max_abs",
                "input_relative_L2",
                "sha256",
            ]
        )
        for nt in order:
            b.threads(backend, nt)
            for k, g in enumerate(graphs):
                for j, p in enumerate(routes):
                    call(g, p)
                    y = np.ctypeslib.as_array(
                        (C.c_float * 4096).from_address(g.y)
                    ).reshape(8, 512)
                    ref, ideal = [a[j * 8 : j * 8 + 8] for a in refs[k]]
                    rel = relative(y, ref)
                    err = np.abs(y - ref).max()
                    quality.writerow(
                        [index, nt, k, j, rel, err, relative(y, ideal), digest(y)]
                    )
                    assert np.isfinite(y).all() and rel <= 1e-5 and err <= 1e-4, (
                        nt,
                        k,
                        j,
                        rel,
                        err,
                    )
            vf.flush()
            print(stamp(), index, nt, "threads", flush=True)
            for r in range(4):
                for regime in list(regimes)[:: 1 if (index + r) % 2 else -1]:
                    paths = regimes[regime]
                    for pair in range(4):
                        a = (pair + r + index - 1) % 4
                        for pos, k in enumerate(
                            pairlist[a][:: 1 if (index + r + a) % 2 else -1]
                        ):
                            g = graphs[k]
                            for p in paths:
                                call(g, p)
                            times = [call(g, p) for p in paths]
                            timing.writerows(
                                (
                                    index,
                                    nt,
                                    regime,
                                    r,
                                    a,
                                    pos,
                                    k,
                                    j,
                                    j if regime == "rotate" else 0,
                                    dt,
                                )
                                for j, dt in enumerate(times)
                            )
                tf.flush()
    for g in graphs:
        g.close()
    b.api("ggml_backend_free", None, b.P)(backend)
    print(stamp(), "done", index, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Validation requires assertions")
    if len(sys.argv) == 3:
        run(int(sys.argv[1]), Path(sys.argv[2]))
    else:
        d = Path("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
        d.mkdir()
        detected = json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    "-B",
                    "-c",
                    "import backend,json;print(json.dumps(backend.detect()))",
                ],
                text=True,
            )
        )
        assert detected == [b.cpu_name], detected
        files = (
            [Path(f) for f in ["protocol.md", "backend.py", "bench.py"]]
            + [b.runtime / f for f in [b.cpu_name, "ggml-base.dll", "libomp.dll"]]
            + [b.baseline.lab.WORK / "qwen-assets.json"]
        )
        write(
            d / "design.json",
            dict(
                utc=stamp(),
                python=sys.version,
                platform=platform.platform(),
                numpy=np.__version__,
                cpu=os.environ.get("PROCESSOR_IDENTIFIER"),
                logical=os.cpu_count(),
                omp={k: v for k, v in os.environ.items() if k.startswith("OMP_")},
                detected=detected,
                sha256={p.name: digest(p.read_bytes()) for p in files},
            ),
        )
        for i in [1, 2]:
            folder = d / str(i)
            folder.mkdir()
            subprocess.run(
                [sys.executable, "-B", "bench.py", str(i), str(folder)], check=True
            )
