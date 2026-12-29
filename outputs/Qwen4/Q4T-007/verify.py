import numpy as np, sys, json, csv
from pathlib import Path

sys.path.insert(0, "../Q4T-006")
from fetch import source

d = Path(sys.argv[1])
t = dict(np.load("trace.npz"))
with source.open("rb") as f:
    n = int.from_bytes(f.read(8), "little")
    h = json.loads(f.read(n))
with (d / "routes.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["block", "step", "input_token", *[f"expert_{i}" for i in range(8)]])
    for l in (23, 24):
        a = t[f"{l}_ids"]
        x = t[f"{l}_x"]
        print(
            l,
            "unique vectors, ordered routes",
            len(np.unique(x, axis=0)),
            len(np.unique(a, axis=0)),
        )
        for i, r in enumerate(a):
            w.writerow([l, i, t["tokens"][i], *r])
        off = (
            h[f"model.language_model.layers.{l}.mlp.experts.gate_up_proj"][
                "data_offsets"
            ][0]
            + 8
            + n
        )
        for j, k in enumerate(["gate", "up"]):
            assert (
                np.load(d / f"blk.{l}.ffn_{k}_exps.weight.npy").tobytes()
                == t[f"{l}_{k}"].tobytes()
            )
            ref = np.load(d / f"ref{l}_{k}.npy")
            for i in (0, 95, 191):
                for s in (0, 7):
                    z = np.fromfile(
                        source,
                        dtype="<u2",
                        count=512 * 2048,
                        offset=off + (int(a[i, s]) * 2 + j) * 512 * 2048 * 2,
                    )
                    mat = (z.astype("<u4") * 65536).view("<f4").reshape(512, 2048)
                    check = (mat.astype("d") * x[i]).sum(axis=1)
                    np.testing.assert_allclose(check, ref[i, s], rtol=1e-10, atol=1e-10)
print("Native output bytes identical. 24 sampled BF16 products verified.")
for p in [1, 2]:
    z = np.genfromtxt(d / f"time{p}.csv", delimiter=",", skip_header=1)
    means = z[:, -1].reshape(-1, 192).mean(1) / 1000
    print(
        p,
        "median IQ3 and IQ4",
        *[np.median(means[z[::192, 3].astype(int) // 2 % 2 == j]) for j in (0, 1)],
        "max call us",
        z[:, -1].max() / 1000,
    )
