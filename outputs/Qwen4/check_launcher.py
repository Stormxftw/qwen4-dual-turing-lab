"""Exercise the distributed cmd launcher for three requests plus five follow-ups."""
import subprocess, time, socket
import experiment as e
from datetime import datetime, timezone

l = e.l
folder = e.root / ("launcher-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
folder.mkdir()
log = folder / "server.log"
with socket.socket() as probe:
    probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    probe.bind((l.HOST, l.PORT))
with log.open("wb") as f:
    child = subprocess.Popen(
        [str(e.b.HERE / "Start-Qwen4-Turing.cmd")], stdout=f, stderr=subprocess.STDOUT
    )
    try:
        start = time.monotonic()
        while b"TUNED READY http" not in log.read_bytes():
            if child.poll() is not None or time.monotonic() - start > 360:
                raise RuntimeError(f"Launcher did not report ready. See {log}")
            time.sleep(0.25)
        assert l.api("v1/models")["data"][0]["id"] == l.ALIAS
        result = dict(ready_s=time.monotonic() - start, requests=[])
        for i in range(1, 9):
            start = time.monotonic()
            response = l.api("v1/chat/completions", e.read(e.ref / "request.json"))
            elapsed = time.monotonic() - start
            l.write_json(folder / f"response-{i}.json", response)
            item = dict(
                i=i,
                seconds=elapsed,
                free_GiB=l.host_memory()["available_physical_bytes"] / 2**30,
                tps=response["timings"]["predicted_per_second"],
                cache=response["timings"]["cache_n"],
                exact=e.content(folder, i) == e.content(e.ref, 1),
                finish=response["choices"][0]["finish_reason"],
            )
            result["requests"].append(item)
            l.write_json(folder / "check.json", result)
            print(item, flush=True)
            assert item["exact"] and item["finish"] == "stop" and not item["cache"]
    finally:
        if child.poll() is None:
            subprocess.run(["taskkill", "/PID", str(child.pid), "/T", "/F"], check=True)
