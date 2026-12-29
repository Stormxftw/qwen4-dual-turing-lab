"""Exercise installed native GGML tensors with recorded Q4T-007 routes."""
from pathlib import Path
import sys, subprocess, statistics, json, hashlib, ctypes as C, time, os
import numpy as np

root = Path(__file__).resolve().parent
q = root.parent
work = q.parents[1] / "work" / "engine"
if not __debug__:
    raise RuntimeError("Assertions required")
if len(sys.argv) == 1:
    allruns = []
    for variant in ("control", "fast", "fast", "control"):
        result = json.loads(
            subprocess.check_output(
                [sys.executable, "-B", __file__, variant], text=True
            )
        )
        print(variant, [round(a["us"], 2) for a in result], flush=True)
        if allruns:
            assert [a["hash"] for a in result] == [a["hash"] for a in allruns[0]]
        allruns.append(result)
    (root / "kernel.json").write_text(json.dumps(allruns, indent=2))
    sys.exit()
variant = sys.argv[1]
path = q / "Q4T-005/backend.py"
src = (
    path.read_text()
    .replace("runtime = baseline.lab.SERVER.parent", "runtime = folder")
    .replace("ggml-cpu-haswell.dll", "ggml-cpu.dll")
)
src = (
    src.replace("for layer in [20, 24, 23, 27]:", "for layer in [24]:")
    .replace('["gate", "up"]', '["gate","up","down"]')
    .replace("== (2048, 512, 256)", "in [(2048,512,256),(512,2048,256)]")
    .replace(
        "x = require(new3(ctx, 0, k, 1, 1))",
        "x = require(new3(ctx,0,k,8 if k==512 else 1,1))",
    )
    .replace(
        '[m["size"], 8192, 32, 16384]', '[m["size"],16384 if k==512 else 8192,32,n*8*4]'
    )
)
from types import ModuleType

b = ModuleType("bindings")
b.__file__ = str(path)
b.folder = work / ("control" if variant == "control" else "local/bin")
exec(compile(src, str(path), "exec"), vars(b))
t = dict(np.load(q / "Q4T-007/trace.npz"))
x = t["24_x"]
gate = t["24_gate"]
down = np.ascontiguousarray((gate / (1 + np.exp(-gate))) * t["24_up"], dtype="f")
ids = t["24_ids"]
cpu = b.require(b.init())
b.threads(cpu, 6)
result = []
for m in b.metadata():
    g = b.Graph(cpu, m)
    kind = m["kind"]
    xs = down if kind == "down" else x
    out = np.empty((192, 8, m["shape"][1]), "f")
    means = []
    for rd in range(5):
        times = []
        for i, (v, r) in enumerate(zip(xs, ids)):
            C.memmove(g.x, v.ctypes.data, v.nbytes)
            C.memmove(g.ids, r.ctypes.data, 32)
            start = time.perf_counter_ns()
            rc = b.compute(cpu, g.graph)
            times.append(time.perf_counter_ns() - start)
            assert rc == 0
            if not rd:
                C.memmove(out[i].ctypes.data, g.y, out[i].nbytes)
        if rd:
            means.append(statistics.mean(times) / 1000)
    result.append(
        dict(
            variant=variant,
            kind=kind,
            us=statistics.median(means),
            means=means,
            hash=hashlib.sha256(out).hexdigest(),
            native_exact=np.array_equal(out, t["24_" + kind])
            if kind != "down"
            else None,
        )
    )
    g.close()
print(json.dumps(result))
