import baseline as b
from pathlib import Path
import subprocess, time

l = b.lab
folder = b.HERE / "evidence"
with (folder / "launcher.log").open("wb") as log:
    start = time.monotonic()
    proc = subprocess.Popen(
        [str(b.HERE / "Start-Qwen4.cmd")], stdout=log, stderr=subprocess.STDOUT
    )
    try:
        l.wait_ready(proc)
        ready = time.monotonic() - start
        models = l.api("v1/models")["data"]
        assert models[0]["id"] == l.ALIAS
        response = l.api(
            "v1/chat/completions",
            dict(
                model=l.ALIAS,
                messages=[
                    dict(
                        role="user",
                        content="What is 37 plus 15? Reply only with the number.",
                    )
                ],
                temperature=0,
                max_tokens=32,
            ),
        )
        answer = response["choices"][0]["message"]["content"]
        print(ready, answer)
        l.write_json(
            folder / "launcher.json",
            dict(seconds=ready, alias=l.ALIAS, response=response),
        )
        assert answer.strip() == "52"
    finally:
        if proc.poll() is None:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], check=True)
