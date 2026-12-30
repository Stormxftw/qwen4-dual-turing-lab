"""Experimental fast launcher: MTP-3 draft + F16 KV on 4K context.

Validated config 'mtp3_f16kv' (see rework/REPORT.md):
  - compiled server work/engine/compatible with release CUDA + Haswell CPU plugin
  - tuned expert placement plus MTP block 40 experts on CPU
  - --spec-type draft-mtp --spec-draft-n-max 3
  - F16 KV cache (needed for 6/6 on archived reference prompts; Q8_0 KV failed unpack)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import tuned  # noqa: E402


def command():
    cmd = tuned.command()
    cmd[0] = str(tuned.lab.WORK / "engine" / "compatible" / "llama-server.exe")
    cmd[cmd.index("-ot") + 1] = r"^blk\.(2[4-9]|3[0-4]|40)\.ffn_.*_exps\.weight=CPU"
    cmd[cmd.index("-ctk") + 1] = "f16"
    cmd[cmd.index("-ctv") + 1] = "f16"
    cmd += ["--spec-type", "draft-mtp", "--spec-draft-n-max", "3"]
    return cmd


if __name__ == "__main__":
    try:
        sys.exit(tuned.serve(args=command(), label="MTP FAST"))
    except KeyboardInterrupt:
        sys.exit(130)
    except (RuntimeError, OSError) as error:
        sys.exit(f"{error} Check the server output above.")
