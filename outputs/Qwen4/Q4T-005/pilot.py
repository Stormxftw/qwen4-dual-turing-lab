import backend as b, ctypes as c, numpy as np

backend = b.init()
b.threads(backend, 2)
for m in b.metadata()[:4:2]:
    g = b.Graph(backend, m)
    x = np.random.default_rng(42).normal(size=2048).astype("f")
    ids = np.arange(8, dtype="i")
    c.memmove(g.x, x.ctypes.data, 8192)
    c.memmove(g.ids, ids.ctypes.data, 32)
    print(m, b.compute(backend, g.graph), flush=True)
    y = np.ctypeslib.as_array((c.c_float * 4096).from_address(g.y)).reshape(8, 512)
    ref, ideal = b.reference(g, ids)
    print(
        y[0, :4],
        ref[0, :4],
        np.max(np.abs(y - ref)),
        np.linalg.norm(y - ref) / np.linalg.norm(ref),
        np.linalg.norm(y - ideal) / np.linalg.norm(ideal),
        flush=True,
    )
    g.close()
