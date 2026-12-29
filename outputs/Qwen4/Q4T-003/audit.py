"""Reconstruct the paired results. --grade executes extracted functions only inside the existing restricted container."""
import csv, math, sys, subprocess, re, json
from statistics import mean, median
from pathlib import Path
from trial import e, l, here, sha, command, placement, chat, fixed
from cases import TASKS, tests

root = Path(sys.argv[1])
grade = "--grade" in sys.argv
design = e.read(root / "design.json")
checks = root / "checks"
checks.mkdir(exist_ok=True)
for p in [
    here / "trial.py",
    here / "protocol.md",
    here.parent / "Q4T-002" / "cases.py",
    here.parent / "baseline.py",
    here.parent / "tuned.py",
    here.parent / "experiment.py",
    here.parent.parent / "Arete-Baseline.py",
    l.SERVER,
    l.WORK / "qwen-assets.json",
    e.ref / "request.json",
    e.ref / "response-1.json",
]:
    assert sha(p) == design["sha256"][p.name], p
if grade:
    assert (
        subprocess.check_output(
            ["docker", "image", "inspect", "--format", "{{.Id}}", l.DOCKER_IMAGE],
            text=True,
        ).strip()
        == design["docker"]
    )


def check(name, source):
    key = name + "-" + e.digest(source)
    path = checks / (key + ".json")
    l.TESTS = tests(name)
    if grade and not path.exists():
        (checks / (key + ".js")).write_text(source, encoding="utf8")
        data = l.check_code(source)
        if data["returncode"] in (125, 126, 127):
            raise RuntimeError(data)
        l.write_json(
            path, dict(result=data, tests=e.digest(l.TESTS), code=e.digest(source))
        )
    data = e.read(path)
    assert data["tests"] == e.digest(l.TESTS) and data["code"] == e.digest(
        source
    ) == e.digest((checks / (key + ".js")).read_text(encoding="utf8"))
    r = data["result"]
    count = len(TASKS[name][1])
    m = re.fullmatch(r"(\d+)/" + str(count) + " passed", r["output"].strip())
    hits = int(m[1]) if m else 0
    return hits, count, r["returncode"] == 0 and hits == count


def save(name, rows):
    with (root / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


ids = e.read(root / "target.json")
assert len(ids) == 192
assert design["order"] == ["P1", "L1", "L2", "P2"]
logp = {}
answers = {}
sources = {}
runs = []
chats = []
for label in design["order"]:
    d = root / label
    g = label[0]
    plan = e.read(d / "plan.json")
    assert plan["command"] == command(g)
    loc = placement(d / "server.log", g)
    assert json.loads(json.dumps(loc)) == e.read(d / "placement.json")
    assert loc["MiB"] == (4524 if g == "P" else 4992)
    for idx, key, size, fmt, backend in loc["tensors"]:
        assert fmt == (
            "q4_K" if key == "down" else "iq3_s" if int(idx) < 24 else "iq4_xs"
        )
    order = list(TASKS)
    if label[-1] == "2":
        order.reverse()
    assert plan["order"] == ["warmup", "fixed1", "fixed2"] + order
    rates = []
    for name in plan["order"]:
        r = e.read(d / (name + ".json"))
        out = r["response"]
        t = out["timings"]
        assert t["cache_n"] == 0
        assert math.isclose(
            t["predicted_per_second"],
            1000 * (t["predicted_n"] - 1) / t["predicted_ms"],
            rel_tol=1e-6,
        )
        if name.startswith("fixed"):
            assert (
                r["request"] == fixed(ids)
                and out["tokens"] == ids
                and t["predicted_n"] == 192
            )
            assert t["prompt_n"] == 13
            rates.append(t["predicted_per_second"])
            continue
        assert r["request"] == chat(name)
        c = out["choices"][0]
        text = c["message"]["content"]
        answers[label, name] = text
        if name == "warmup":
            continue
        stream = c["logprobs"]["content"]
        assert len(stream) == t["predicted_n"] and all(
            len(x["top_logprobs"]) == 5 for x in stream
        )
        assert bytes(b for item in stream for b in item["bytes"]).decode("utf8") == text
        logp[label, name] = stream
        fence = re.fullmatch(
            r"\s*```(?:js|javascript)?\s*\n(.*?)\n```\s*", text, re.DOTALL
        )
        src = (fence[1] if fence else text).strip()
        sources[label, name] = src
        hits, n, ok = check(name, src)
        chats.append(
            dict(
                launch=label,
                task=name,
                n=t["predicted_n"],
                tps=t["predicted_per_second"],
                http_s=r["seconds"],
                finish=c["finish_reason"],
                hits=hits,
                cases=n,
                passed=ok,
                sha256=e.digest(text),
            )
        )
    data = [json.loads(s) for s in (d / "memory.jsonl").read_text().splitlines()]
    w = [v for v in data if v["phase"].startswith("fixed")]
    assert {v["phase"] for v in w} == {"fixed1", "fixed2"}
    runs.append(
        dict(
            launch=label,
            cpu_MiB=loc["MiB"],
            cuda0_MiB=loc["gpu"][0][1],
            cuda1_MiB=loc["gpu"][1][1],
            fixed1=rates[0],
            fixed2=rates[1],
            tps=mean(rates),
            chat_tps=mean(v["tps"] for v in chats[-5:]),
            samples=len(w),
            resident=median(x["ws"] for x in w) / 2**30,
            free=min(x["host"]["available_physical_bytes"] for x in w) / 2**30,
            private=median(x["private"] for x in w) / 2**30,
            pages=mean(x["pages_in_s"] for x in w),
            clock0=median(int(x["gpus"][0]["clocks.sm"]) for x in w),
            clock1=median(int(x["gpus"][1]["clocks.sm"]) for x in w),
            warmup_exact=answers[label, "warmup"] == e.content(e.ref, 1),
        )
    )
save("launches.csv", runs)
save("chats.csv", chats)


def top(x):
    return [(v["id"], v["logprob"]) for v in x["top_logprobs"]]


def margin(x):
    v = top(x)
    return v[0][1] - v[1][1]


def compare(a, b):
    result = dict(
        first_score=None,
        first_rank=None,
        first_token=None,
        checked=0,
        p_id=None,
        l_id=None,
        p_piece=None,
        l_piece=None,
        p_margin=None,
        l_margin=None,
        first_step_delta=None,
    )
    for i, (x, y) in enumerate(zip(a, b), 1):
        result["checked"] = i
        if i == 1:
            result["first_step_delta"] = abs(top(x)[0][1] - top(y)[0][1])
        if top(x) != top(y) and not result["first_score"]:
            result["first_score"] = i
        if [v[0] for v in top(x)] != [v[0] for v in top(y)] and not result[
            "first_rank"
        ]:
            result["first_rank"] = i
        if x["id"] != y["id"]:
            result.update(
                first_token=i,
                p_id=x["id"],
                l_id=y["id"],
                p_piece=repr(x["token"]),
                l_piece=repr(y["token"]),
                p_margin=margin(x),
                l_margin=margin(y),
            )
            break
    assert result["first_token"] or len(a) == len(b)
    return result


rows = []
for i in "12":
    a, b = "P" + i, "L" + i
    for name in TASKS:
        rows.append(
            dict(
                pair=i,
                task=name,
                raw_equal=answers[a, name] == answers[b, name],
                source_equal=sources[a, name] == sources[b, name],
                **compare(logp[a, name], logp[b, name])
            )
        )
save("divergence.csv", rows)
repeats = []
for g in "PL":
    for name in TASKS:
        a, b = g + "1", g + "2"
        repeats.append(
            dict(
                group=g,
                task=name,
                text=answers[a, name] == answers[b, name],
                top5_stream=logp[a, name] == logp[b, name],
            )
        )
save("repeat.csv", repeats)
for g in "PL":
    r = [x for x in runs if x["launch"][0] == g]
    print(g, "fixed", mean(x["tps"] for x in r), "chat", mean(x["chat_tps"] for x in r))
for i in "12":
    p, q = [next(x for x in runs if x["launch"] == g + i)["tps"] for g in "PL"]
    print(i, "L/P", q / p, "above 40", q > 40)
