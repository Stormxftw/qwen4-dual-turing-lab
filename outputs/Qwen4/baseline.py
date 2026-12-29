"""Qwen4 text baseline using the existing lab's request, telemetry and Docker tests."""
import argparse
import importlib.util
import json
from pathlib import Path
import socket
import subprocess

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("lab", HERE.parent / "Arete-Baseline.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
lab.OUTPUTS = HERE
lab.PORT = 18988
lab.ALIAS = "qwen4-35b-a3b-ud-q3-k-xl"
assets = json.loads((lab.WORK / "qwen-assets.json").read_text())
lab.MODEL = lab.WORK / "models" / assets["files"][0]["rfilename"]


def command():
    return [
        str(lab.SERVER),
        "-m",
        str(lab.MODEL),
        "-dev",
        "CUDA0,CUDA1",
        "-sm",
        "layer",
        "--fit",
        "on",
        "-fitt",
        "640,512",
        "-fa",
        "on",
        "-ctk",
        "q8_0",
        "-ctv",
        "q8_0",
        "-c",
        "4096",
        "-b",
        "128",
        "-ub",
        "128",
        "-t",
        "6",
        "-np",
        "1",
        "--jinja",
        "--reasoning",
        "off",
        "--alias",
        lab.ALIAS,
        "--host",
        lab.HOST,
        "--port",
        str(lab.PORT),
    ]


lab.command = command


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("serve", "benchmark"))
    mode = parser.parse_args().mode
    if not lab.SERVER.is_file():
        parser.exit(1, f"Missing runtime {lab.SERVER}\n")
    for item in assets["files"]:
        path = lab.WORK / "models" / item["rfilename"]
        if not path.is_file() or path.stat().st_size != item["size"]:
            parser.exit(
                1, f"Missing or incomplete {path}. Run python work/fetch-qwen.py\n"
            )
    try:
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            probe.bind((lab.HOST, lab.PORT))
        if mode == "benchmark":
            return lab.benchmark()
        print(
            f"Qwen4 at http://{lab.HOST}:{lab.PORT}/v1 | {lab.ALIAS} | Ctrl+C to stop",
            flush=True,
        )
        return subprocess.call(command(), env=lab.server_environment())
    except KeyboardInterrupt:
        return 130
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
