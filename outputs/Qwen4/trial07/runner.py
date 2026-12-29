import sys
from pathlib import Path
root=Path(__file__).resolve().parent
task=sys.argv[1]
origin=root.parent/{"Wayfare":"repair05","Binwise":"trial06-final"}[task]
sys.path.insert(0,str(origin))
from agent import *
from guard import greens,losses
from draft import diff,info,decide,transition

def run():
    port()
    d=root/task
    app=d/'app'
    app.mkdir(parents=True)
    skill=read("SKILLS.md")
    spec=read("TASK.md")
    args=command()
    files=seed_files()
    base=files.copy()
    drafting=False
    lost=[]
    fixHashes={n:sha((root/n).read_text()) for n in ['runner.py','pair.py','draft.py','PROTOCOL.md']}
    prior=json.loads(read('run-20261229T125527Z/design.json' if task=='Wayfare' else 'B/design.json'))
    assert all(sha(read(n))==h for n,h in prior['hashes'].items())
    assert prior['args']==args and prior['task']==spec and prior['skills']==skill and prior['system']==system
    save(d/'design.json',dict(start=now(),task=task,args=args,system=system,assignment=spec,skills=skill,image=image,controller=fixHashes,source=prior['hashes'],seed={k:sha(v) for k,v in files.items()}))
    print(d,flush=True)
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
                if drafting:
                    ctx += info(base,files,lost,clip)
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
                decision=None
                wasDraft=drafting
                protected=revision(base)
                count = gate(seen, (sha(json.dumps(files, sort_keys=True)), raw))
                try:
                    if count > 1:
                        status = "blocked"
                        last = (
                            "Already performed; no changes. Choose a different action. "
                            + dest
                        )
                    elif cmd == "DIFF":
                        last=diff(base,files,line.split()[1] if len(line.split())>1 else None)
                    elif cmd == "WORKING":
                        last,_=apply(base.copy(),"READ "+line.partition(" ")[2])
                    elif cmd == "DISCARD" and drafting:
                        base,files,drafting=transition(base,files,"restore")
                        status="discard"
                        last="Draft discarded. Protected files restored."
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
                    lost=losses(green[protected],green[rev],cache[rev]) if changed in core else []
                    decision=decide(drafting,lost) if changed in core else 'auxiliary'
                    save(t/'decision.json',dict(file=changed,prior=protected,candidate=rev,
                        editing_draft=wasDraft,decision=decision,lost=lost,report=cache[rev]))
                    (t/'candidate.diff').write_bytes(diff(base,files).encode())
                    if decision=='auxiliary':
                        base[changed]=files[changed]
                        (app/changed).write_bytes(files[changed].encode())
                    else:
                        base,files,drafting=transition(base,files,decision)
                        if decision=='promote':
                            for name,value in base.items():
                                if not (app/name).exists() or (app/name).read_bytes()!=value.encode():
                                    (app/name).write_bytes(value.encode())
                        elif decision=='restore':
                            last="Draft discarded after failed correction. Working copy restored. "+clip(str(cache[rev]),900)
                            changed=None
                        else:
                            last="Staged failed edit. "+last
                        status=decision
                        print("Decision",decision,"working",cache[revision(base)]['passed'],flush=True)
                    rev=revision(files)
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
                        working={k:sha(v) for k,v in base.items()},draft=drafting,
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
                if not drafting and ready(base, passed):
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
            turns=i, outstanding_draft=drafting,
            hashes={k: sha(v) for k, v in base.items()},
        ),
    )
    print(reason, flush=True)


if __name__ == "__main__":
    run()
