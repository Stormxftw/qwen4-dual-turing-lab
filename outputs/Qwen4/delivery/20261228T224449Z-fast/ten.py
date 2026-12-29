"""Use 10 late CPU expert blocks only when both GPUs have launch headroom."""
import sys
import tuned


def command():
    args = tuned.command()
    args[args.index("-ts") + 1] = "16,26"
    args[args.index("-ot") + 1] = r"^blk\.(2[4-9]|3[0-3])\.ffn_.*_exps\.weight=CPU"
    return args


if __name__ == "__main__":
    try:
        sys.exit(tuned.serve(command(), "FAST"))
    except KeyboardInterrupt:
        sys.exit(130)
    except (RuntimeError, OSError) as exc:
        sys.exit(f"{exc} Check VRAM and port 18988, or use Start-Qwen4-Turing.cmd.")
