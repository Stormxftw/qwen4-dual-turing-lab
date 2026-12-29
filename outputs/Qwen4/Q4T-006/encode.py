from pathlib import Path
import sys, json, concurrent.futures, csv, time
from fetch import store, source, sha

here = Path(__file__).resolve().parent
prev = here.parent / "Q4T-005"
sys.path.insert(0, str(prev))
import bench as h
import numpy as np

b = h.b
packed = store / "matched.bin"
quant = b.api("ggml_quantize_chunk", b.S, b.I, b.P, b.P, b.L, b.L, b.L, b.P)
decode = {
    i: b.api("dequantize_row_" + fmt, None, b.P, b.P, b.L)
    for i, fmt in [(21, "iq3_s"), (23, "iq4_xs")]
}
importance = np.ones(2048, dtype="f")
x, ids = h.inputs()


def product(a):
    return np.einsum("ij,j->i", a, x, dtype=np.float64)


def sq(a):
    return np.einsum("ij,ij->", a, a, dtype=np.float64)


def encode(i):
    w = (raw[i, offset : offset + 512].astype("<u4") << 16).view("<f4")
    assert w.flags.c_contiguous and np.isfinite(w).all()
    buf = np.empty((512, 2048), dtype="f")
    result = []
    y = product(w)
    for t in [21, 23]:
        dst = chunks[t][i]
        size = quant(
            t, w.ctypes.data, dst.ctypes.data, 0, 512, 2048, importance.ctypes.data
        )
        assert size == dst.nbytes
        decode[t](dst.ctypes.data, buf.ctypes.data, buf.size)
        assert np.isfinite(buf).all()
        result.extend([sq(w.astype("d") - buf), float(np.sum((product(buf) - y) ** 2))])
    return [i, h.digest(w), sq(w), float(np.sum(y * y)), *result], y


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    assert sha(source) == json.load(open("source.json"))["asset"]["lfs"]["sha256"]
    for t in decode:
        b.api("ggml_quantize_init", None, b.I)(t)
    with source.open("rb") as f:
        length = int.from_bytes(f.read(8), "little")
        hdr = json.loads(f.read(length))
    h.write(here / "header.json", hdr)
    meta = []
    refs = []
    tmp = store / "matched.partial"
    with tmp.open("wb") as out, open(
        "reconstruction.csv", "w", newline=""
    ) as log, concurrent.futures.ThreadPoolExecutor(6) as pool:
        writer = csv.writer(log)
        writer.writerow(
            [
                "layer",
                "kind",
                "expert",
                "float32_hash",
                "w_ss",
                "y_ss",
                "iq3_w_sse",
                "iq3_y_sse",
                "iq4_w_sse",
                "iq4_y_sse",
            ]
        )
        for layer in [23, 24]:
            item = hdr[f"model.language_model.layers.{layer}.mlp.experts.gate_up_proj"]
            assert item["dtype"] == "BF16" and item["shape"] == [256, 1024, 2048]
            raw = np.memmap(
                source,
                dtype="<u2",
                mode="r",
                offset=8 + length + item["data_offsets"][0],
                shape=tuple(item["shape"]),
            )
            records = {}
            for kind, offset in [("gate", 0), ("up", 512)]:
                print(h.stamp(), layer, kind, flush=True)
                chunks = {
                    t: np.empty((256, mb * 4096), dtype="u1")
                    for t, mb in [(21, 110), (23, 136)]
                }
                values = list(pool.map(encode, range(256)))
                writer.writerows([layer, kind, *row] for row, _ in values)
                log.flush()
                refs.append(np.stack([y for _, y in values]))
                for t, v in chunks.items():
                    records[t, kind] = dict(
                        name=f"blk.{layer}.ffn_{kind}_exps.type{t}",
                        layer=layer,
                        kind=kind,
                        dtype=t,
                        shape=[2048, 512, 256, 1],
                        size=v.nbytes,
                        start=out.tell(),
                        sha256=h.digest(v),
                    )
                    v.tofile(out)
            meta.extend(records[t, k] for t in (21, 23) for k in ("gate", "up"))
    tmp.replace(packed)
    np.save("bf16-products.npy", np.stack(refs))
    h.write(
        here / "encoded.json",
        dict(
            meta=meta,
            sha256=sha(packed),
            x=h.digest(x),
            imatrix=h.digest(importance),
            reference=sha(here / "bf16-products.npy"),
            errors=sha(here / "reconstruction.csv"),
        ),
    )
    print(h.stamp(), "complete")
