# Trial 06 | Binwise inventory repair, rollback off vs on

**2026-12-29 UTC · Completed pair.** A repaired both defects in four turns. B rejected two invalid programs, then remained at the original baseline after seven turns. The gate protected the baseline but did not improve task completion in this pair.

[Start A](Start-Binwise-A.cmd) · [A source ZIP](Binwise-A.zip) · [Desktop](A/demo1280.png) · [Mobile](A/demo390.png) · [B inspection ZIP](Binwise-B.zip) · [Comparison CSV](comparison.csv)

## Methods

[Protocol and amendments](PROTOCOL.md) · [Brief](TASK.md) · [Original fixture](seed/app.js) · [Runner](pair.py) · [Public and hidden tests](checks.py) · [Guard](guard.py)

Can rollback improve autonomous repair on an unfamiliar app? The experimenter built a synthetic three-item supply room with signed history and localStorage, then specified two defects. A strict less-than check disallowed issuing the last units. Undo subtracted the absolute movement instead of reversing its sign. The model received symptoms and requirements, no solution or line hints. A reference implementation was generated only in the control process. Neither arm had access to its code, hidden diagnostics or the other arm's results. These are repairs of provided source, not independent app builds.

Fixed order A then B, separate local llama-server processes. Same Qwen4-35B-A3B UD-Q3_K_XL, b13743 CUDA 12.4, RTX 2070 SUPER and RTX 2080, split 15,27, CPU experts in blocks 24–34, 6 threads, Q8_0 KV, 8192 context, temperature zero, seed 42, 2350 output cap, no prompt reuse. The controller resets history, cache and files for each session. No mid-run changes or hints in the scored pair. Scripted Chromium with isolated origins ran in unprivileged offline Docker with no host mounts, read-only root, bounded resources and internal Chromium sandbox disabled. The model could request browser probes and inspect or edit allowlisted files. The same prior skill sheet in both arms retained an irrelevant currency tip.

Both arms recorded changes to public passes for each new app revision. A retained regressions. B restored the previous files on loss of any named passing assertion, browser errors or width violations, reporting the loss automatically. The same 24-turn limit, seven nonwriting turn limit, third identical command on unchanged files and automatic submission criteria applied. Selection required all 13 public assertions, no errors, desktop and mobile width checks and documentation. Hidden grading of submissions waited until both stopped.

### Infrastructure failures and controls

[First partial attempt](../trial06/progress.log) and [second partial attempt](../trial06-pair/progress.log) stopped in A on turn two before any candidate decision or B launch. Browser invocation exceeded 32 s and then 150 s. The invalid script left form submission unhandled. Navigation during evaluation was the suspected mechanism. The corrected harness cancels native submit navigation at document bubble phase after the app listener. No assertion changed. The [archived bad candidate](../trial06-pair/A/turn-02/app.js) then returned syntax and workflow errors promptly. The 150 s ceiling stayed fixed across the fresh pair. Both attempts are preserved, excluded from elapsed times and scores. [Control scores](controls.log) for the untouched seed and in-memory reference were byte-identical before and after this amendment. Additional [native check](native_check.py) without this safeguard confirmed A depleted Tape to zero, restored four after reload and undo, and retained four after another reload at both widths.

## Results

| Measure | [A without rollback](A/design.json) | [B with rollback](B/design.json) |
|---|---:|---:|
| UTC start | 13:09:43.232 | 13:11:01.148 |
| UTC stop | 13:11:00.891 | 13:13:01.285 |
| Elapsed seconds | 77.659 | 120.137 |
| Turns | 4 | 7 |
| Regressive candidates / rollbacks | 1 / 0 | 2 / 2 |
| Retained edits | 2 | 0 |
| Prompt / generated tokens | 5955 / 337 | 9291 / 1022 |
| Peak combined tokens | 2151 | 2188 |
| Prefill / decode seconds | 39.100 / 8.729 | 55.837 / 33.391 |
| Aggregate decode tokens/s | 38.61 | 30.61 |
| Stop | Submitted | No progress |

[Ledger A](A/ledger.csv) · [Ledger B](B/ledger.csv) · [Audit output](audit.log) · [Action log](progress.log). Times include server startup and public tests, exclude final grading. Rates divide generated tokens by summed server decode seconds. Fixed order, cache state, distinct outputs and a single pair preclude throughput or general causal claims.

A and B had identical request payloads and reply text for turns one and two. After reading the source, both replaced lines 42–76 with the correct arithmetic but left a redundant closing delimiter on line 78. The resulting script could not load. The four recorded workflow errors were incomplete test sequences. A reread the broken file and replaced the extra delimiter with render(). [A's final diff](A/changes.diff) contains both fixes plus a redundant second startup render. The duplicate was preserved. No tests or selectors were modified.

B [rolled back the same edit](B/turn-02/decision.json) and [a second invalid replacement](B/turn-03/decision.json). It read lines 1–79. Its repeated replacement and then two repeated reads were blocked against the same restored state. The third occurrence of that read ended the run. [B's final hashes](B/end.json) match the starting files. The no-repeat rule and loss of the broken draft from the active editor are plausible contributors. This pair cannot separate them.

### Independent grading per width

| Workflow | Seed | Reference | A | B |
|---|---:|---:|---:|---:|
| Public | 10/13 | 13/13 | 13/13 | 10/13 |
| Mixed ledger and undo | 7/11 | 11/11 | 11/11 | 7/11 |
| Dynamic boundaries | 0/8 | 8/8 | 8/8 | 0/8 |
| Invalid quantities | 5/5 | 5/5 | 5/5 | 5/5 |
| Total | 22/37 | 37/37 | 37/37 | 22/37 |

[Seed](baseline/scores.json) · [Reference](reference/scores.json) · [A](A/scores.json) · [B](B/scores.json). Same counts at 1280 and 390. These are paired widths and related assertions with cascading failures, not independent tasks. [Supplementary demonstration](diagnostic.log) outside scoring combined receipts, depletion, reload and undo. A passed 4/4, B 1/4 at each width. No physical device or production readiness claims.

## Reproduction and demonstration

Python on PATH is required. Use Start-Binwise-A.cmd for the successful build at loopback port 18998. On a fresh origin select Tape, Issue, 4, Record, reload, then Undo latest. Expect 0 then 4. B at port 18997 retains both defects and is for inspection only. Local data persists separately. Stop previews with Ctrl+C. Static bytes and both ZIPs were verified. Automatic OS browser opening was not exercised.

In a new sibling directory copy the top-level scripts, protocol, task, skills and seed only. Keep workbench, model paths, pinned Docker image and runtime available. Use Python 3.12 and Docker Desktop. The canary additionally requires the archived second failed attempt. Run from that directory.

~~~powershell
python -B canary.py
python -B controls.py
python -B pair.py
python -B compare.py
python -B diagnostic.py
python -B native_check.py
python -B verify.py
~~~

Replay reconstructs all accepted and rejected candidates and retained hashes. [Manifest](SHA256SUMS.txt) covers the scored archive except itself. The two incomplete attempts have separate manifests.

**Next milestone** — compare immediate rollback with keeping a rejected draft in an isolated editor for one corrective turn while the working copy stays protected. Use identical inputs and test budgets.
