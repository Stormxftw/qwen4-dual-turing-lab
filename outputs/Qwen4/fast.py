"""Check the installed GGUF and warm the measured dual-Turing placement."""
import os, sys, subprocess
from pathlib import Path
import tuned


def command():
    sys.path.insert(0, str(Path(__file__).resolve().parent / "Q4T-005"))
    import backend as b

    u = b.require(
        b.api("gguf_init_from_file", b.P, b.Z, b.GGUF)(
            os.fsencode(b.model), b.GGUF(True, None)
        )
    )
    try:
        find = b.api("gguf_find_tensor", b.L, b.P, b.Z)
        dtype = b.api("gguf_get_tensor_type", b.I, b.P, b.L)
        eligible = []
        for layer in range(40):
            types = []
            for kind in ("gate", "up", "down"):
                i = find(u, f"blk.{layer}.ffn_{kind}_exps.weight".encode())
                if i < 0:
                    raise RuntimeError(f"Missing {kind} experts at block {layer}")
                types.append(dtype(u, i))
            if types == [23, 23, 12]:
                eligible.append(layer)
    finally:
        b.api("gguf_free", None, b.P)(u)
    if eligible[:11] != list(range(24, 35)):
        raise RuntimeError(f"Unexpected IQ4_XS gate/up and Q4_K down layout {eligible}")
    gpus = sorted(tuned.lab.gpu_memory(), key=lambda g: g["pci.bus_id"])
    if [g["name"] for g in gpus] != [
        "NVIDIA GeForce RTX 2070 SUPER",
        "NVIDIA GeForce RTX 2080",
    ]:
        raise RuntimeError("Expected the 2070 SUPER then 2080 in PCI bus order.")
    free = [int(g["memory.free"]) for g in gpus]
    print(f"Qwen4 | CPU blocks 24-34, IQ4_XS gate/up | free GPU MiB {free}", flush=True)
    if free[0] < 7000 or free[1] < 7800:
        print(
            "Low GPU headroom. If loading fails, close GPU workloads or use Start-Qwen4.cmd.",
            flush=True,
        )
    return tuned.command()


def warm():
    print("Testing prompt processing and decode...", flush=True)
    result = tuned.lab.api(
        "completion",
        dict(
            prompt=" ".join(str(i) for i in range(80)),
            n_predict=2,
            ignore_eos=True,
            cache_prompt=False,
            temperature=0,
            stream=False,
        ),
    )
    stats = result["timings"]
    if stats["predicted_n"] != 2 or stats["prompt_n"] < 128:
        raise RuntimeError(f"Incomplete warm-up {stats}")
    print(f"Warm-up passed ({stats['prompt_n']} input, 2 output tokens).", flush=True)


if __name__ == "__main__":
    try:
        sys.exit(tuned.serve(command(), "FAST", warm))
    except KeyboardInterrupt:
        sys.exit(130)
    except (
        RuntimeError,
        OSError,
        ValueError,
        subprocess.SubprocessError,
        KeyError,
    ) as exc:
        sys.exit(f"{exc} Check VRAM and port 18988. Fallback: Start-Qwen4.cmd")
