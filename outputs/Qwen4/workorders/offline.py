import json, subprocess, uuid, base64
from pathlib import Path

here = Path(__file__).resolve().parent
image = "sha256:a389fd715b1b5cdd5a858f8103292ce1cf33d2735b947a12789763b4a7a2a50c"


def browser(files, expression="document.title", width=1280, pic=None):
    name = "qwen-ui-" + uuid.uuid4().hex[:12]
    args = [
        "docker",
        "run",
        "--pull=never",
        "--rm",
        "--name",
        name,
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--memory=768m",
        "--cpus=2",
        "--pids-limit=100",
        "--shm-size=128m",
        "--tmpfs",
        "/tmp:rw,nosuid,nodev,noexec,size=128m",
        "--user=1000:1000",
        "-e",
        "HOME=/tmp",
        "--workdir=/tmp",
        "--entrypoint=node",
        "-i",
        image,
        "-e",
        (here.parent / "workbench" / "browser.cjs").read_text(encoding="utf8"),
    ]
    try:
        o = subprocess.run(
            args,
            input=json.dumps(
                dict(files=files, expr=expression, width=width, pic=bool(pic))
            ),
            capture_output=True,
            text=True,
            encoding="utf8",
            timeout=150,
        )
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=45)
        raise
    if o.returncode:
        raise RuntimeError((o.stderr + o.stdout)[-1100:])
    v = json.loads(o.stdout)
    if pic:
        Path(pic).write_bytes(base64.b64decode(v.pop("image"), validate=True))
    return v


if __name__ == "__main__":
    print(browser({"index.html": "<title>TEST</title><button>Sandbox</button>"}))
