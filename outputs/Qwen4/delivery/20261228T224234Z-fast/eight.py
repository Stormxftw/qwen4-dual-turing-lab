"""Qwen4 UD-Q3_K_XL. Keep IQ3_S experts on CUDA and eleven IQ4_XS gate/up pairs on CPU."""
import sys
import tuned


def command():
    args = tuned.command()
    args[args.index("-t") + 1] = "8"
    return args


if __name__ == "__main__":
    try:
        sys.exit(tuned.serve(command(), "FAST"))
    except KeyboardInterrupt:
        sys.exit(130)
    except (RuntimeError, OSError) as exc:
        sys.exit(f"{exc} Check VRAM and port 18988, or use Start-Qwen4-Turing.cmd.")
