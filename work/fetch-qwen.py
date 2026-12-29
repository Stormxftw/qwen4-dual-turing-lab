"""Resume and check both pinned Unsloth shards. Run one copy at a time."""
import concurrent.futures as cf
import hashlib
import json
import pathlib
import time

import requests

base = "unsloth/Qwen4-35B-A3B-GGUF"
rev = "b068eeccbecff93347583944ec4d42bca763b8ce"
root = pathlib.Path(__file__).resolve().parent
files = [
    x
    for x in requests.get(
        f"https://huggingface.co/api/models/{base}/revision/{rev}?blobs=true",
        timeout=30,
    ).json()["siblings"]
    if x["rfilename"].startswith("UD-Q3_K_XL/")
]
if len(files) != 2:
    raise RuntimeError("Expected two GGUF shards")
files.sort(key=lambda f: f["rfilename"])
(root / "qwen-assets.json").write_text(
    json.dumps(dict(repo=base, revision=rev, files=files), indent=2)
)
step = 32 * 1024**2
for x in files:
    p = root / "models" / x["rfilename"]
    p.parent.mkdir(exist_ok=True)
    n = x["size"]
    print(p, n, flush=True)
    url = f"https://huggingface.co/{base}/resolve/{rev}/{x['rfilename']}"
    tmp = p.with_suffix(".part")
    if not p.exists():
        if not tmp.exists():
            for m in p.parent.glob(p.stem + ".ok*"):
                m.unlink()
        tmp.touch()

        def get(i):
            end = min(i + step, n) - 1
            marker = tmp.with_suffix(".ok" + str(i))
            if marker.exists():
                return
            for j in range(6):
                try:
                    with requests.get(
                        url + f"?range={i}&try={j}",
                        headers={"Range": f"bytes={i}-{end}"},
                        timeout=60,
                        stream=True,
                    ) as r:
                        if (
                            r.status_code != 206
                            or r.headers["Content-Range"] != f"bytes {i}-{end}/{n}"
                        ):
                            raise ValueError(r.status_code)
                        with tmp.open("r+b") as f:
                            f.seek(i)
                            for block in r.iter_content(1024**2):
                                f.write(block)
                            if f.tell() != end + 1:
                                raise IOError("Short range response")
                    marker.touch()
                    return
                except Exception as e:
                    print(type(e), str(e)[:50], flush=True)
                    if j == 5:
                        raise
                    time.sleep(2**j)

        with cf.ThreadPoolExecutor(10) as pool:
            for k, _ in enumerate(pool.map(get, range(0, n, step))):
                if k % 32 == 0:
                    print(k, time.ctime(), flush=True)
    h = hashlib.sha256()
    with (p if p.exists() else tmp).open("rb") as f:
        for b in iter(lambda: f.read(8388608), b""):
            h.update(b)
    if h.hexdigest() != x["lfs"]["sha256"]:
        if not p.exists():
            for m in p.parent.glob(p.stem + ".ok*"):
                m.unlink()
        raise RuntimeError(
            f"SHA256 mismatch for {p.name}. Check existing files before retrying."
        )
    if not p.exists():
        tmp.rename(p)
    for m in p.parent.glob(p.stem + ".ok*"):
        m.unlink()
    print("verified", h.hexdigest(), flush=True)
