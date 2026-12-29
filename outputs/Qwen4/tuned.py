"""Q4T-001 fixed placement. Optionally discard cold pages once after startup."""
import ctypes
import baseline as b
import subprocess
import sys

lab = b.lab
PLACEMENT = [
    "--fit",
    "off",
    "-ngl",
    "99",
    "-ts",
    "15,27",
    "-ot",
    r"^blk\.(2[4-9]|3[0-4])\.ffn_.*_exps\.weight=CPU",
]
wait = lab.wait_ready


def trim_after_load(child):
    wait(child)
    if child.poll() is not None:
        raise RuntimeError("Server exited before memory release")
    if not ctypes.windll.psapi.EmptyWorkingSet(ctypes.c_void_p(int(child._handle))):
        raise ctypes.WinError()
    print("Released the server working set once after model load.", flush=True)


def command():
    args = b.command()
    args[args.index("--fit") : args.index("-fa")] = PLACEMENT
    return args


def serve(args=None, label="TUNED", warm=None):
    import socket

    for item in b.assets["files"]:
        path = lab.WORK / "models" / item["rfilename"]
        if not path.is_file() or path.stat().st_size != item["size"]:
            raise RuntimeError(f"Missing or incomplete model shard {path}")
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        probe.bind((lab.HOST, lab.PORT))
    print(f"Loading Qwen4 on both GPUs. Wait for {label} READY.", flush=True)
    with subprocess.Popen(args or command(), env=lab.server_environment()) as child:
        try:
            trim_after_load(child)
            if warm is not None:
                warm()
            print(
                f"{label} READY http://{lab.HOST}:{lab.PORT}/v1 | {lab.ALIAS} | Ctrl+C to stop",
                flush=True,
            )
            return child.wait()
        finally:
            if child.poll() is None:
                child.terminate()


if __name__ == "__main__":
    try:
        sys.exit(serve())
    except KeyboardInterrupt:
        sys.exit(130)
    except (RuntimeError, OSError) as error:
        sys.exit(
            f"{error} Check the server output above. Stop competing servers or use Start-Qwen4.cmd."
        )
