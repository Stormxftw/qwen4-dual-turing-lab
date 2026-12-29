"""Smoke test only our own launcher, including real inference and cleanup."""
from run import *

d = root / ("smoke-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
d.mkdir()
with socket.socket() as s:
    s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    s.bind((l.HOST, l.PORT))
log = d / "server.log"
with log.open("wb") as f, subprocess.Popen(
    [str(q / "Start-Qwen4-Lab.cmd")], stdout=f, stderr=f
) as child:
    try:
        end = time.monotonic() + 360
        while b"LAB READY http" not in log.read_bytes():
            if child.poll() is not None or time.monotonic() > end:
                raise RuntimeError(log)
            time.sleep(0.25)
        assert l.api("v1/models")["data"][0]["id"] == l.ALIAS
        refdata = load(ref / "unpack.json")
        response = l.api("v1/chat/completions", refdata["payload"])
        save(d / "response.json", response)
        assert (
            response["choices"][0]["message"]["content"]
            == refdata["reply"]["choices"][0]["message"]["content"]
        )
        print("unpack exact", d, flush=True)
    finally:
        if child.poll() is None:
            subprocess.run(["taskkill", "/PID", str(child.pid), "/T", "/F"], check=True)
