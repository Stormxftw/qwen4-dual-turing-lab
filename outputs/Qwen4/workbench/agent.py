from pathlib import Path
import json, sys, subprocess, time, socket, hashlib, re, traceback
from datetime import datetime, timezone
from sandbox import browser, here, image

sys.path.insert(0, str(here.parent))
import tuned

lab = tuned.lab


def utc():
    return datetime.now(timezone.utc).isoformat()


def read(p):
    return p.read_text(encoding="utf-8-sig")


def save(p, x):
    p.write_text(json.dumps(x, indent=2, ensure_ascii=False), encoding="utf8")


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


allowed = ["index.html", "style.css", "app.js", "README.md", "probe.js", "PLAN.md"]
spec = read(here / "TASK.md")
skill = read(here / "SKILLS.md")
system = """You are the only developer. Build a real working app from scratch in a local sandbox. You can use ONE action per response. No markdown fences or explanation. FIRST LINE is a command, following lines are its literal content. Wait for the next turn after each action.
WRITE filename   (next lines replace whole file)
APPEND filename   (next lines append if needed)
PATCH filename   (next lines exact unique old text, a line ===, then replacement text)
READ filename [first_line] [last_line]
LIST
SKILL
CHECK   (runs browser workflows and returns report)
PROBE   (next lines JS expression to evaluate in fresh Chromium)
TEST    (runs your saved probe.js expression)
DONE    (after checks pass and docs exist)
Allowed files: index.html style.css app.js README.md probe.js PLAN.md. No shell. Avoid extra lines after content. Files persist between turns. Your context refreshes each turn. Keep each file compact (<1400 tokens). First WRITE PLAN.md with your brief design and file plan (under 110 words). Then build index.html, app.js and style.css as separate actions. Run CHECK, repair as needed, write README.md and submit DONE."""


def trim(s, n):
    return s if len(s) <= n else s[:n] + " [truncated]"


def run():
    d = here / ("trial-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    restore = len(sys.argv) > 1
    if restore:
        d = Path(sys.argv[1]).resolve()
        assert d.parent == here and d.name.startswith("trial-")
    out = d / "app"
    out.mkdir(parents=True, exist_ok=restore)
    files = {p: read(out / p) for p in allowed if (out / p).exists()}
    hist = [json.loads(read(p)) for p in sorted(d.glob("turn-*/tool.json"))]
    latest = hist[-1]["result"] if hist else skill
    print(d, flush=True)
    args = tuned.command()
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind((lab.HOST, lab.PORT))
    if not restore:
        save(
            d / "design.json",
            dict(
                start=utc(),
                args=args,
                task=spec,
                skills=skill,
                system=system,
                image=image,
            ),
        )
    with (d / "server.log").open("ab") as log, subprocess.Popen(
        args, env=lab.server_environment(), stdout=log, stderr=log
    ) as child:
        try:
            tuned.trim_after_load(child)
            for i in range(len(hist) + 1, 27):
                turn = d / f"turn-{i:02}"
                turn.mkdir(exist_ok=True)
                names = " ".join(f"{k}({len(v)} chars)" for k, v in files.items())
                history = " / ".join(f"{h['action']} {h['status']}" for h in hist[-9:])
                ctx = f"{spec}\nTurn {i}/26. Files: {names or 'empty'}\nPlan: {trim(files.get('PLAN.md',''),580)}\nRecent: {history}\n"
                if "index.html" in files:
                    html = files["index.html"]
                    ctx += (
                        "HTML tag#id: "
                        + str(
                            re.findall(r'<([\w-]+)[^>]*?\bid=["\x27]([^"\x27]+)', html)
                        )
                        + "\n"
                    )
                    ctx += (
                        "HTML classes: "
                        + str(re.findall(r'class=["\x27]([^"\x27]+)', html))[:420]
                        + "\n"
                    )
                ctx += "Last tool result:\n" + trim(latest, 3300)
                hint = d / "supervisor.txt"
                if hint.exists():
                    ctx += "\nSupervisor: " + trim(read(hint), 450)
                ctx += "\nNext ONE action. File content must be complete, no trailing explanation."
                payload = dict(
                    model=lab.ALIAS,
                    messages=[
                        dict(role="system", content=system),
                        dict(role="user", content=ctx),
                    ],
                    temperature=0,
                    seed=42,
                    max_tokens=1780,
                    cache_prompt=False,
                    stream=False,
                    chat_template_kwargs=dict(enable_thinking=False),
                )
                save(turn / "request.json", payload)
                print(utc(), "thinking", i, flush=True)
                start = time.monotonic()
                reply = lab.api("v1/chat/completions", payload, timeout=240)
                save(turn / "response.json", reply)
                choice = reply["choices"][0]
                raw = choice["message"]["content"].strip()
                line, _, body = raw.partition("\n")
                parts = line.strip().split()
                cmd = parts[0].upper() if parts else ""
                f = parts[1] if len(parts) > 1 else ""
                if body.startswith("```") and body.endswith("```"):
                    body = body.partition("\n")[2][:-3].rstrip()
                status = "ok"
                try:
                    if cmd in ("WRITE", "APPEND", "PATCH", "READ"):
                        if f not in allowed:
                            raise ValueError("Use an allowed filename")
                        if cmd == "READ":
                            a = int(parts[2]) if len(parts) > 2 else 1
                            b = int(parts[3]) if len(parts) > 3 else 999
                            latest = "\n".join(files[f].splitlines()[max(0, a - 1) : b])
                        else:
                            if cmd == "PATCH":
                                old, sep, new = body.partition("\n===\n")
                                if not sep or files[f].count(old) != 1:
                                    raise ValueError(
                                        "Patch context must match exactly once"
                                    )
                                value = files[f].replace(old, new, 1)
                            else:
                                value = (
                                    (files.get(f, "") if cmd == "APPEND" else "")
                                    + body
                                    + "\n"
                                )
                            if len(value) > 30000:
                                raise ValueError("30k character limit")
                            files[f] = value
                            for p in (turn / f, out / f):
                                p.write_text(value, encoding="utf8", newline="\n")
                            latest = f"Saved {f} ({len(value)} chars)."
                            if choice["finish_reason"] == "length":
                                latest += (
                                    " Truncated. APPEND the remaining content. Tail: "
                                    + value[-400:]
                                )
                            if f == "index.html":
                                latest += "\n" + value[:2100]
                    elif cmd == "LIST":
                        latest = names
                    elif cmd == "SKILL":
                        latest = skill
                    elif cmd in ("CHECK", "PROBE", "TEST"):
                        if cmd == "CHECK":
                            expr = json.loads(read(here / "public.json"))
                        else:
                            expr = body if cmd == "PROBE" else files["probe.js"]
                        info = browser(files, expr, pic=turn / "screen.png")
                        if cmd == "CHECK":
                            info["mobile"] = browser(
                                files,
                                "document.documentElement.scrollWidth <= innerWidth",
                                390,
                                turn / "mobile.png",
                            )["ui"]
                        save(turn / "browser.json", info)
                        latest = json.dumps(info, ensure_ascii=False)
                        if info["errors"] or (
                            cmd == "CHECK"
                            and (
                                info["results"]
                                != ["created", "reloaded and edited", "deleted"]
                                or info["mobile"]["scroll"] > 390
                            )
                        ):
                            status = "failed"
                    elif cmd == "DONE":
                        if not all(k in files for k in allowed[:4]) or not any(
                            h["action"] == "CHECK" and h["status"] == "ok" for h in hist
                        ):
                            raise ValueError("Finish files and pass CHECK before DONE")
                        latest = "Submitted"
                    else:
                        raise ValueError(
                            "Invalid action. Return one command on first line and raw content below it."
                        )
                except Exception as exc:
                    status = "failed"
                    latest = type(exc).__name__ + ": " + str(exc)[:1200]
                    (turn / "error.log").write_text(traceback.format_exc())
                rec = dict(
                    action=line[:100],
                    status=status,
                    result=latest,
                    seconds=time.monotonic() - start,
                    utc=utc(),
                    hashes={k: digest(v) for k, v in files.items()},
                )
                hist.append(rec)
                save(turn / "tool.json", rec)
                print(
                    i,
                    line[:80],
                    status,
                    choice["finish_reason"],
                    reply["timings"]["predicted_n"],
                    latest[:90],
                    flush=True,
                )
                if cmd == "DONE" and status == "ok":
                    break
        finally:
            if child.poll() is None:
                child.terminate()


if __name__ == "__main__":
    run()
