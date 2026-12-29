import sys, os, json, ctypes as C, numpy as np, traceback, time
from pathlib import Path

sys.path.insert(0, "../Q4T-005")
import backend as b
from backend import P, I, L, S, Z, bind, require, api

assert __debug__
F = C.c_float
B = C.c_bool


class Model(C.Structure):
    _fields_ = [
        ("devices", P),
        ("over", P),
        ("ngl", I),
        ("modes", I * 4),
        ("split", P),
        ("other", P * 3),
        ("flags", B * 6),
    ]


class Context(C.Structure):
    _fields_ = [
        ("dims", I * 9),
        ("types", I * 5),
        ("rope", F * 6),
        ("yarn", I),
        ("cb", P),
        ("data", P),
        ("kv", I * 3),
        ("cache", S),
        ("share", F),
        ("rest", P * 3),
        ("flags", B * 6),
        ("tail", P * 3),
    ]


class Batch(C.Structure):
    _fields_ = [("n", I), ("ptrs", P * 6)]


class Tensor(C.Structure):
    _fields_ = [
        ("type", I),
        ("buffer", P),
        ("ne", L * 4),
        ("nb", S * 4),
        ("op", I),
        ("params", I * 16),
        ("flags", I),
        ("src", P * 10),
    ]


class Override(C.Structure):
    _fields_ = [("pat", Z), ("buft", P)]


print("ABI", *[C.sizeof(t) for t in [Model, Context, Batch]], flush=True)
os.environ.update(b.baseline.lab.server_environment())
print(b.detect())
lib = C.CDLL(str(b.runtime / "llama.dll"))


def fn(name, r, *a):
    return bind(lib, "llama_" + name, r, *a)


fn("backend_init", None)()
mp = fn("model_default_params", Model)()
cp = fn("context_default_params", Context)()
print(list(cp.dims), list(cp.types), list(mp.modes), flush=True)
split = (F * 2)(15, 27)
over = (Override * 2)(
    Override(
        rb"^blk\.(23|2[4-9]|3[0-4])\.ffn_.*_exps\.weight",
        api("ggml_backend_cpu_buffer_type", P)(),
    )
)
mp.over = C.addressof(over)
mp.ngl = 99
mp.split = C.addressof(split)
model = require(fn("model_load_from_file", P, Z, Model)(os.fsencode(b.model), mp))
name = api("ggml_get_name", Z, P)
op = api("ggml_op_desc", Z, P)
get = api("ggml_backend_tensor_get", None, P, P, S, S)


def arr(p, n, t):
    a = Tensor.from_address(p)
    assert a.type == t and a.nb[0] == 4 and a.ne[0] == n, (
        list(a.ne),
        list(a.nb),
        a.type,
    )
    out = np.empty(n, dtype="i" if t == 26 else "f")
    get(p, out.ctypes.data, 0, out.nbytes)
    return out


targets = {
    f"blk.{l}.ffn_{k}_exps.weight".encode(): (l, k)
    for l in [23, 24]
    for k in ["gate", "up"]
}
rows = {}
errors = []
step = -1


@C.CFUNCTYPE(B, P, B, P)
def callback(p, ask, user):
    try:
        if op(p) != b"MUL_MAT_ID":
            return False
        w, x, ids = Tensor.from_address(p).src[:3]
        key = name(w)
        if step < 0:
            if ask:
                print("prefill", key, flush=True)
            return False
        if step == 0 and ask:
            print("node", name(p), key, name(x), name(ids), flush=True)
        if key not in targets:
            return False
        if ask:
            return True
        z = Tensor.from_address(p)
        assert list(z.ne) == [512, 8, 1, 1] and z.type == 0 and z.nb[1] == 2048
        y = np.empty((8, 512), "f")
        get(p, y.ctypes.data, 0, y.nbytes)
        idx = targets[key]
        assert idx not in rows
        rows[idx] = (arr(x, 2048, 0), arr(ids, 8, 26), y)
        return True
    except BaseException:
        errors.append(traceback.format_exc())
        return False


cp.dims[0:3] = [512, 128, 128]
cp.dims[7:9] = [6, 6]
cp.kv[:2] = [8, 8]
cp.types[4] = 1
cp.flags[3] = False
cp.cb = C.cast(callback, P)
ctx = require(fn("init_from_model", P, P, Context)(model, cp))
vocab = fn("model_get_vocab", P, P)(model)
prompt = (
    b"Write a JavaScript function for scheduling. Return the implementation only.\n"
)
buf = (I * 128)()
n = fn("tokenize", I, P, Z, I, P, I, B, B)(
    vocab, prompt, len(prompt), buf, 128, True, True
)
assert 0 < n < 128
ids = json.loads(Path("../Q4T-003/run-20261228T174808Z/target.json").read_text())
assert len(ids) == 192
decode = fn("decode", I, P, Batch)
batch = fn("batch_get_one", Batch, P, I)
print("prompt", buf[:n], flush=True)

# Callback only records single-token graph nodes during the target steps.
assert decode(ctx, batch(buf, n)) == 0
assert not errors, errors[:1]
data = {f"{l}_{k}": [] for l in (23, 24) for k in ("x", "ids", "gate", "up")}
for step, tok in enumerate(ids):
    rows.clear()
    a = I(tok)
    assert decode(ctx, batch(C.byref(a), 1)) == 0
    assert not errors, errors[:1]
    assert len(rows) == 4, rows.keys()
    for l in (23, 24):
        x, r, g = rows[l, "gate"]
        xx, rr, u = rows[l, "up"]
        assert np.array_equal(x, xx) and np.array_equal(r, rr)
        assert len(set(r)) == 8 and min(r) >= 0 and max(r) < 256
        for key, v in zip(["x", "ids", "gate", "up"], [x, r, g, u]):
            assert np.isfinite(v).all()
            data[f"{l}_{key}"].append(v)
    if step % 32 == 0:
        print("step", step, time.time(), flush=True)
np.savez("trace.npz", **data, prompt=buf[:n], tokens=ids)
fn("free", None, P)(ctx)
fn("model_free", None, P)(model)
fn("backend_free", None)()
print("complete", flush=True)
