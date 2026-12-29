"""Bindings for the installed b13743 ggml CPU backend. ABI declarations in abi/."""
import ctypes as C
import os, sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
import baseline

model = baseline.lab.MODEL
runtime = baseline.lab.SERVER.parent
dll_dir = os.add_dll_directory(str(runtime))
P, I, L, S, Z = C.c_void_p, C.c_int, C.c_int64, C.c_size_t, C.c_char_p


def bind(lib, name, result, *args):
    f = getattr(lib, name)
    f.restype = result
    f.argtypes = args
    return f


def require(p):
    if not p:
        raise RuntimeError("ggml returned a null pointer")
    return p


base = C.CDLL(str(runtime / "ggml-base.dll"))


def api(*args):
    return bind(base, *args)


class GGUF(C.Structure):
    _fields_ = [("no_alloc", C.c_bool), ("ctx", P)]


class Context(C.Structure):
    _fields_ = [("mem_size", S), ("mem_buffer", P), ("no_alloc", C.c_bool)]


class Traits(C.Structure):
    _fields_ = [("from_float", P), ("vec_dot", P), ("vec_dot_type", I), ("nrows", L)]


def metadata():
    u = require(
        api("gguf_init_from_file", P, Z, GGUF)(os.fsencode(model), GGUF(True, None))
    )
    entries = []
    try:
        data = api("gguf_get_data_offset", S, P)(u)
        for layer in [20, 24, 23, 27]:
            for kind in ["gate", "up"]:
                name = f"blk.{layer}.ffn_{kind}_exps.weight"
                i = api("gguf_find_tensor", L, P, Z)(u, name.encode())
                assert i >= 0
                t = api("gguf_get_tensor_type", I, P, L)(u, i)
                shape = api("gguf_get_tensor_ne", C.POINTER(L), P, L)(u, i)[:4]
                start = data + api("gguf_get_tensor_offset", S, P, L)(u, i)
                size = api("gguf_get_tensor_size", S, P, L)(u, i)
                entries.append(
                    dict(
                        name=name,
                        layer=layer,
                        kind=kind,
                        dtype=t,
                        shape=shape,
                        start=start,
                        size=size,
                    )
                )
    finally:
        api("gguf_free", None, P)(u)
    return entries


def detect():
    reg = C.CDLL(str(runtime / "ggml.dll"))
    bind(reg, "ggml_backend_load_all_from_path", None, Z)(os.fsencode(runtime))
    loaded = bind(C.windll.kernel32, "GetModuleHandleW", P, C.c_wchar_p)
    return [p.name for p in runtime.glob("ggml-cpu-*.dll") if loaded(p.name)]


if __name__ == "__main__":
    print(metadata())
    print(detect())
cpu_name = "ggml-cpu-haswell.dll"
cpu = C.CDLL(str(runtime / cpu_name))
bind(cpu, "ggml_cpu_init", None)()
init = bind(cpu, "ggml_backend_cpu_init", P)
threads = bind(cpu, "ggml_backend_cpu_set_n_threads", None, P, I)
traits = bind(cpu, "ggml_get_type_traits_cpu", C.POINTER(Traits), I)
compute = api("ggml_backend_graph_compute", I, P, P)
ptr = api("ggml_get_data", P, P)
nbytes = api("ggml_nbytes", S, P)
new3 = api("ggml_new_tensor_3d", P, P, I, L, L, L)
new2 = api("ggml_new_tensor_2d", P, P, I, L, L)


class Graph:
    def __init__(self, backend, m):
        self.meta = m
        self.backend = backend
        k, n, count, _ = m["shape"]
        assert (k, n, count) == (2048, 512, 256)
        assert traits(m["dtype"]).contents.vec_dot_type == 15
        ctx = self.ctx = require(
            api("ggml_init", P, Context)(Context(4 * 1024**2, None, True))
        )
        w = require(new3(ctx, m["dtype"], k, n, count))
        x = require(new3(ctx, 0, k, 1, 1))
        ids = require(new2(ctx, 26, 8, 1))
        y = require(api("ggml_mul_mat_id", P, P, P, P, P)(ctx, w, x, ids))
        self.graph = require(api("ggml_new_graph", P, P)(ctx))
        api("ggml_build_forward_expand", None, P, P)(self.graph, y)
        self.buf = require(api("ggml_backend_alloc_ctx_tensors", P, P, P)(ctx, backend))
        assert [nbytes(t) for t in (w, x, ids, y)] == [m["size"], 8192, 32, 16384]
        self.w, self.x, self.ids, self.y = [require(ptr(t)) for t in (w, x, ids, y)]
        with model.open("rb") as f:
            f.seek(m["start"])
            if f.readinto((C.c_byte * m["size"]).from_address(self.w)) != m["size"]:
                raise IOError(m["name"])

    def close(self):
        api("ggml_backend_buffer_free", None, P)(self.buf)
        api("ggml_free", None, P)(self.ctx)


def reference(g, ids):
    import numpy as np

    x = np.ctypeslib.as_array((C.c_float * 2048).from_address(g.x))
    quant = C.create_string_buffer(api("ggml_row_size", S, I, L)(15, 2048))
    q8 = np.empty_like(x)
    api("quantize_row_q8_K_ref", None, P, P, L)(g.x, quant, 2048)
    api("dequantize_row_q8_K", None, P, P, L)(quant, q8.ctypes.data, 2048)
    unpack = api(
        "dequantize_row_" + {21: "iq3_s", 23: "iq4_xs"}[g.meta["dtype"]], None, P, P, L
    )
    a = np.empty((512, 2048), dtype=np.float32)
    refs = np.empty((len(ids), 512), dtype=np.float64)
    ideal = np.empty_like(refs)
    for j, idx in enumerate(ids):
        unpack(g.w + int(idx) * (g.meta["size"] // 256), a.ctypes.data, a.size)
        refs[j] = np.einsum("ij,j->i", a, q8, dtype=np.float64)
        ideal[j] = np.einsum("ij,j->i", a, x, dtype=np.float64)
    return refs, ideal
