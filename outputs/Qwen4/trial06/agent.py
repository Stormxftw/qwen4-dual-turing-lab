from guard import greens, losses
"""Autonomous run. No interactive input, restore, external hints or shell actions."""
from runtime import *
from grade import public, seed_files
from checks import browser, check, image
import re, hashlib, traceback
from datetime import datetime, timezone

core = ("index.html", "app.js", "style.css")
allowed = (*core, "README.md", "PLAN.md", "probe.js")


def now():
    return datetime.now(timezone.utc).isoformat()


def save(p, v):
    p.write_text(json.dumps(v, indent=2, ensure_ascii=False), encoding="utf8")


def sha(x):
    return hashlib.sha256(x.encode()).hexdigest()


def clip(x, n):
    return x if len(x) <= n else x[:n] + " [truncated; use READ ranges]"


def read(n):
    return (here / n).read_text(encoding="utf-8-sig")


system = """You are the only developer. Repair the provided app in the existing folder. No human coaching. Respond with ONE tool command on line one and only literal content on subsequent lines. No explanations or markdown fences. The controller saves your files. The next turn gives feedback. Allowed commands:
WRITE filename (new files only, content starts on line TWO)
READ filename [first last] (numbered lines)
FIND filename text
REPLACE filename first last (inclusive line numbers; new text on following lines, no line numbers)
Use only REPLACE to edit existing files. Line numbers refer to the current file.
LIST or SKILL
CHECK (cached public diagnostics for current revision)
PROBE (a browser JS expression on next lines)
TEST (run saved probe.js expression)
DONE
Allowed files: PLAN.md, index.html, app.js, style.css, README.md, probe.js. You may inspect and edit the existing files in any order. Browser checks are automatic on each app revision. Completion is automatic when public checks pass."""


def lines(s, a, b):
    v = s.splitlines()
    if a < 1 or a > len(v) or b < a:
        raise ValueError(f"Valid lines 1-{len(v)}")
    return "\n".join(f"{j+1}: {v[j]}" for j in range(a - 1, min(b, len(v))))


def edit(s, cmd, parts, body):
    if cmd == "WRITE":
        return body.rstrip() + "\n"
    if cmd == "REPLACE":
        a, b = map(int, parts[2:4])
        v = s.splitlines()
        if not 1 <= a <= b <= len(v):
            raise ValueError(f"Use inclusive range 1-{len(v)}")
        return "\n".join(v[: a - 1] + body.splitlines() + v[b:]) + "\n"
    raise ValueError("Use REPLACE for existing files.")


def revision(files):
    return sha(json.dumps([files.get(k) for k in core]))


def ready(files, passed):
    return (
        all(files.get(k, "").strip() for k in (*core, "README.md"))
        and revision(files) in passed
    )


def apply(files, raw):
    line, _, body = raw.strip().partition("\n")
    parts = line.split()
    if not parts:
        raise ValueError("Empty response")
    cmd = parts[0].upper()
    f = parts[1] if len(parts) > 1 else ""
    if body.startswith("```") and body.endswith("```"):
        body = body.partition("\n")[2][:-3].rstrip()
    if cmd in ("WRITE", "REPLACE", "READ", "FIND"):
        if f not in allowed:
            raise ValueError("Invalid filename")
        if cmd == "WRITE" and f in files:
            raise ValueError("Existing file. Use REPLACE with current line numbers.")
        if cmd == "REPLACE" and len(parts)!=4:
            raise ValueError("Use REPLACE filename first last")
        if cmd != "WRITE" and f not in files:
            raise ValueError("Missing file. Use WRITE first.")
        s = files.get(f, "")
        if cmd == "READ":
            return (
                lines(
                    s,
                    int(parts[2]) if len(parts) > 2 else 1,
                    int(parts[3]) if len(parts) > 3 else 99999,
                ),
                None,
            )
        if cmd == "FIND":
            q = line.split(None, 2)[2].lower()
            return (
                "\n".join(
                    f"{i}: {r}"
                    for i, r in enumerate(s.splitlines(), 1)
                    if q in r.lower()
                )
                or "No matches",
                None,
            )
        value = edit(s, cmd, parts, body)
        if not value.strip() or len(value) > 30000 or "\x00" in value:
            raise ValueError("Empty or invalid file (30k character maximum)")
        if value == s:
            return "No change. Do not repeat.", None
        files[f] = value
        return f"Saved {f}, {len(value.splitlines())} lines. Tail: " + value[-200:], f
    raise ValueError("Use an allowed command on the first line alone, no prose")


def nextstep(files, good):
    for f in core:
        if not files.get(f):
            return "Create " + f
    if not good:
        return "Fix the reported browser failure. Inspect source or edit it."
    return "Public checks pass. WRITE README.md now."


def gate(seen, key):
    seen[key] = seen.get(key, 0) + 1
    return seen[key]


def run(mode):
    assert mode in ("A","B")
    port()
    d = here / mode
    app = d / "app"
    app.mkdir(parents=True)
    skill = read("SKILLS.md")
    spec = read("TASK.md")
    args = command()
    save(
        d / "design.json",
        dict(
            start=now(), rollback=(mode=="B"),
            args=args,
            task=spec,
            skills=skill,
            system=system,
            image=image,
            hashes={
                n: sha(read(n))
                for n in (
                    "agent.py", "guard.py", "baseline/1280/public.json", "baseline/1280/deplete.json", "baseline/1280/undo.json", "grade.py", "baseline/scores.json", "seed/app.js","seed/index.html","seed/style.css","seed/README.md","pair.py",
                    "checks.py",
                    "runtime.py",
                    "PROTOCOL.md",
                    "SKILLS.md",
                    "TASK.md",
                    "../workbench/sandbox.py",
                    "../workbench/browser.cjs",
                )
            },
        ),
    )
    print(d, flush=True)
    files = seed_files()
    for name,value in files.items():
        (app/name).write_bytes(value.encode())
    green = {revision(files): greens(here/"baseline"/"1280")}
    history = []
    seen = {}
    cache = {revision(files):json.loads(read("baseline/scores.json"))["1280gate"]["report"]}
    passed = set()
    last = skill
    idle = 0
    reason = "turn budget"
    with (d / "server.log").open("wb") as f, subprocess.Popen(
        args, env=lab.server_environment(), stdout=f, stderr=f
    ) as proc:
        try:
            tuned.trim_after_load(proc)
            assert lab.api("props")["default_generation_settings"]["n_ctx"] == 8192
            for i in range(1, 25):
                t = d / f"turn-{i:02}"
                t.mkdir()
                rev = revision(files)
                dest = nextstep(files, rev in passed)
                state = " ".join(
                    f"{k}:{len(v.splitlines())} lines" for k, v in files.items()
                )
                ctx = f"{spec}\nTurn {i}/24. Files: {state or 'empty'}\nRecent actions: {history[-7:]}\nPlan: {clip(files.get('PLAN.md',''),600)}\n"
                if "index.html" in files:
                    ctx += "Markup:\n" + clip(files["index.html"], 3200) + "\n"
                ctx += (
                    "Browser: "
                    + clip(str(cache.get(rev, "pending")), 1000)
                    + "\nLast result: "
                    + clip(last, 10800)
                    + "\nNext goal: "
                    + dest
                    + " One command only."
                )

                def payload(content):
                    return dict(
                        model=lab.ALIAS,
                        messages=[
                            dict(role="system", content=system),
                            dict(role="user", content=content),
                        ],
                        temperature=0,
                        seed=42,
                        max_tokens=2350,
                        cache_prompt=False,
                        stream=False,
                        chat_template_kwargs=dict(enable_thinking=False),
                    )

                while (
                    len(
                        lab.api(
                            "tokenize", dict(content=system + ctx, add_special=False)
                        )["tokens"]
                    )
                    > 5500
                ):
                    ctx = (
                        ctx[: len(ctx) * 3 // 4]
                        + "\nContext shortened. Use smaller line ranges. "
                        + dest
                    )
                request = payload(ctx)
                save(t / "request.json", request)
                start = time.monotonic()
                print(now(), "turn", i, dest, flush=True)
                reply = lab.api("v1/chat/completions", request, timeout=300)
                save(t / "response.json", reply)
                choice = reply["choices"][0]
                raw = choice["message"]["content"].strip()
                line, _, body = raw.partition("\n")
                cmd = line.strip().split(" ")[0].upper()
                status = "ok"
                changed = None
                previous = files.copy()
                count = gate(seen, (sha(json.dumps(files, sort_keys=True)), raw))
                try:
                    if count > 1:
                        status = "blocked"
                        last = (
                            "Already performed; no changes. Choose a different action. "
                            + dest
                        )
                    elif cmd == "LIST":
                        last = state
                    elif cmd == "SKILL":
                        last = skill
                    elif cmd in ("PROBE", "TEST"):
                        last = json.dumps(
                            browser(
                                files, body if cmd == "PROBE" else files["probe.js"]
                            )
                        )
                    elif cmd in ("CHECK", "DONE"):
                        last = "Tests are automatic. " + dest
                    else:
                        last, changed = apply(files, raw)
                        if changed:
                            for p in (t / changed,):
                                p.write_bytes(files[changed].encode())
                            if choice["finish_reason"] == "length":
                                last += " Output truncated. Read tail and use REPLACE."
                except (
                    ValueError,
                    KeyError,
                    IndexError,
                    RuntimeError,
                    subprocess.TimeoutExpired,
                ) as exc:
                    status = "error"
                    last = clip(str(exc), 1600)
                rev = revision(files)
                if all(k in files for k in core) and rev not in cache:
                    report = public(files, t)
                    mobile = browser(
                        files,
                        "document.body.innerText.slice(0,200)",
                        390,
                        t / "mobile.png",
                    )
                    report["mobile_width"] = max(
                        mobile["ui"]["scroll"], mobile["ui"]["width"]
                    )
                    report["errors"] += mobile["errors"]
                    if (
                        report["passed"] == report["total"] == 13
                        and not report["failed"]
                        and not report["errors"]
                        and report["mobile_width"] <= 390
                        and max(report["width"], report["scroll"]) <= 1280
                    ):
                        passed.add(rev)
                    green[rev] = greens(t)
                    cache[rev] = report
                    print("Browser", str(report)[:330], flush=True)
                if changed:
                    lost = losses(green[revision(previous)],green[rev],cache[rev]) if changed in core else []
                    save(t/"decision.json",dict(file=changed,prior=revision(previous),candidate=rev,
                        before=sorted(green[revision(previous)]),after=sorted(green[rev]),lost=lost,report=cache[rev]))
                    if lost and mode=="B":
                        status="rollback"
                        last = ("Automatic rollback. Previous files and line numbers restored. Lost checks: "
                                + str(lost) + ". Rejected revision diagnostics: " + clip(str(cache[rev]),850))
                        print("Rollback",lost,flush=True)
                        files=previous
                        changed=None
                        rev=revision(files)
                    else:
                        (app/changed).write_bytes(files[changed].encode())
                idle = 0 if changed else idle + 1
                history.append(line[:64] + " " + status)
                save(
                    t / "tool.json",
                    dict(
                        action=line[:90],
                        status=status,
                        result=last,
                        seconds=time.monotonic() - start,
                        utc=now(),
                        hashes={k: sha(v) for k, v in files.items()},
                        browser=cache.get(rev),
                        idle=idle,
                        repeats=count,
                    ),
                )
                print(
                    history[-1],
                    choice["finish_reason"],
                    reply["timings"]["predicted_n"],
                    flush=True,
                )
                if ready(files, passed):
                    reason = "automatic submission"
                    break
                if count >= 3 or idle >= 7:
                    reason = "no progress stop"
                    break
        finally:
            if proc.poll() is None:
                proc.terminate()
    save(
        d / "end.json",
        dict(
            reason=reason,
            utc=now(),
            turns=i,
            hashes={k: sha(v) for k, v in files.items()},
        ),
    )
    print(reason, flush=True)


if __name__ == "__main__":
    run(sys.argv[1])
