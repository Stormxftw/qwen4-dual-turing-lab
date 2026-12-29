"""Fetch only the official shard containing the two adjacent study blocks."""
import hashlib, requests, json, time, concurrent.futures as cf
from pathlib import Path

repo = "Qwen/Qwen4-35B-A3B"
rev = "c93e56b88723044caa5fb44d752795e41f7a0cc8"
file = "model-00023-of-00033.safetensors"
store = Path(__file__).resolve().parents[3] / "work" / "q4t006"
source = store / file


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


if __name__ == "__main__":
    store.mkdir(exist_ok=True)
    info = requests.get(
        f"https://huggingface.co/api/models/{repo}/revision/{rev}?blobs=true",
        timeout=30,
    ).json()
    x = next(x for x in info["siblings"] if x["rfilename"] == file)
    print(x, flush=True)
    manifest = dict(repo=repo, revision=rev, asset=x)
    Path("source.json").write_text(json.dumps(manifest, indent=2))
    if not source.exists():
        tmp = source.with_suffix(".part")
        total = x["size"]
        step = 32 * 1024**2
        with tmp.open("wb") as f:
            f.truncate(total)

        def fetch(i):
            end = min(total, i + step) - 1
            for j in range(6):
                try:
                    with requests.get(
                        f"https://huggingface.co/{repo}/resolve/{rev}/{file}?start={i}&retry={j}",
                        headers={"Range": f"bytes={i}-{end}"},
                        stream=True,
                        timeout=60,
                    ) as r:
                        assert (
                            r.status_code == 206
                            and r.headers["Content-Range"] == f"bytes {i}-{end}/{total}"
                        )
                        with tmp.open("r+b") as f:
                            f.seek(i)
                            for buf in r.iter_content(1024**2):
                                f.write(buf)
                            assert f.tell() == end + 1
                    return
                except Exception as exc:
                    print(type(exc).__name__, i, j, flush=True)
                    if j == 5:
                        raise
                    time.sleep(2**j)

        with cf.ThreadPoolExecutor(8) as pool:
            for n, _ in enumerate(pool.map(fetch, range(0, total, step))):
                if n % 16 == 0:
                    print(n, time.ctime(), flush=True)
        if sha(tmp) != x["lfs"]["sha256"]:
            raise RuntimeError("Source SHA-256 mismatch")
        tmp.rename(source)
    elif sha(source) != x["lfs"]["sha256"]:
        raise RuntimeError("Source SHA-256 mismatch")
    print("Verified", x["lfs"]["sha256"], flush=True)
