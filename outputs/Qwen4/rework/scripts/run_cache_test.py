"""Start tuned server once and replay archived agent requests with cache off/on."""
import json
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REWORK = HERE.parent
QWEN = REWORK.parent
sys.path.insert(0, str(QWEN))
sys.path.insert(0, str(QWEN / "Q4T-002"))
import tuned  # noqa: E402

lab = tuned.lab
CACHE = REWORK / "cache"
OUT = REWORK / "runs" / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-cache")
JOBS = [
    ("repair-Pi-off", "workorder-repair/build/Pi", "off", False),
    ("repair-Pi-on", "workorder-repair/build/Pi", "on", True),
    ("cross-Pi-on", "workorder-cross/build/Pi", "on", True),
]


def main():
    OUT.mkdir(parents=True)
    cmd = tuned.command()
    cmd[cmd.index("-c") + 1] = "8192"
    print("RUN", OUT, flush=True)
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind((lab.HOST, lab.PORT))
    (OUT / "start.json").write_text(json.dumps(dict(args=cmd), indent=2), encoding="utf-8")
    with (OUT / "server.log").open("wb") as log:
        server = subprocess.Popen(cmd, env=lab.server_environment(), stdout=log, stderr=log)
        try:
            tuned.trim_after_load(server)
            print("READY", flush=True)
            for name, session, mode, cold in JOBS:
                out = OUT / (name + ".json")
                rc = [sys.executable, "-B", str(CACHE / "replay_cache.py"), "--session", str(QWEN / session),
                      "--mode", mode, "--out", str(out)]
                if cold:
                    rc.append("--cold-start")
                print("JOB", name, flush=True)
                t0 = time.time()
                subprocess.run(rc, check=False)
                print("DONE", name, round(time.time() - t0, 1), "s", flush=True)
        finally:
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    server.kill()
    time.sleep(2)
    (OUT / "end.json").write_text(json.dumps(dict(gpu=lab.gpu_memory()), indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
