"""Start only the exact-match isolated profile; the release install stays intact."""
import os, sys, subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import tuned


def start():
    cmd = tuned.command()
    cmd[0] = str(tuned.lab.WORK / "engine/compatible/llama-server.exe")
    if not Path(cmd[0]).is_file():
        raise RuntimeError("Compatibility build missing")
    os.environ["GGML_CUDA_GRAPH_OPT"] = "1"
    print(
        "LAB BUILD | b13743, release Haswell and CUDA backends, no drafting.",
        flush=True,
    )
    return tuned.serve(cmd, "LAB")


if __name__ == "__main__":
    try:
        sys.exit(start())
    except KeyboardInterrupt:
        sys.exit(130)
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"{exc} Fallback: Start-Qwen4-Turing.cmd")
