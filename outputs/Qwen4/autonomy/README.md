# Wayfare | Autonomous local coding trial 02

**Milestone completed on 2026-12-29 UTC.** One unassisted build was captured, replayed and independently graded. The demo works for ordinary two-decimal inputs. **Acceptance failed.** Do not rely on this build to settle real expenses.

[Launch on Windows](Start-Wayfare.cmd) with Python on PATH. Use Maya, Jules, Theo and enter 240.00 for Jules, 68.45 for Maya and 42.00 for Theo. Expect 350.45 total. Refresh to check persistence, Reset Trip to clear, Ctrl+C in the terminal to stop. [Desktop](run-20261229T071847Z/demo1280.png) · [Mobile](run-20261229T071847Z/demo390.png) · [Unmodified submission ZIP](Wayfare.zip)

## Question and controls

Could the local model complete a new assignment in an empty directory under a fixed controller with zero live corrections? [Brief](TASK.md), [skills](SKILLS.md), [protocol](PROTOCOL.md) and [test definitions](checks.py) were fixed before launch. No training, source templates, supervisor messages during the run, retries of the trial or manual app edits. We supplied file order, interface selectors, tools, automatic next actions, tests and stop rules. Qwen authored the plan and all four deliverables. This measures execution under scaffolding. It does not measure independent project selection, test design or open-ended planning.

Relative to [Bench Repair](../workbench/README.md), the new [controller](agent.py) adds numbered reads, search, line-range replacement, patch diagnostics, automatic checks tied to source revisions, repeated-action limits and automatic submission. [Self-tests](selftest.log) included negative controls on a blank site. The model used only WRITE. Its first complete source passed the public gate, so repair behavior and loop recovery remain untested on live errors.

## Run record

[Design and runtime arguments](run-20261229T071847Z/design.json) · [Turn ledger](run-20261229T071847Z/ledger.csv) · [Progress](progress.log) · [Final hashes](run-20261229T071847Z/end.json)

Qwen4-35B-A3B UD-Q3_K_XL, llama.cpp b13743 CUDA 12.4, RTX 2070 SUPER and RTX 2080, 8 GiB each. Layer split 15,27 with expert weights for blocks 24–34 on CPU, six threads, Q8_0 K/V, flash attention, batch and microbatch 128. Greedy seed 42, reasoning off, no prompt reuse or speculative decoding. Single local stream. The established tuned runtime was used. This trial does not evaluate the experimental runtime or establish output parity.

07:18:47.516 to 07:21:39.445 UTC, 171.93 s wall time including load. Five of 24 turns, all normal stops. Plan 89, HTML 465, JavaScript 1,953, CSS 1,481 and README 317 generated tokens. Ten public checks passed on turn four with no reported browser errors or horizontal overflow at the initial widths. The controller reused that source result on turn five and automatically submitted. No edits after submission. Replaying the five responses reproduced every app file hash. The ledger sums 6,222 input and 4,305 generated tokens over separate calls. Aggregate decode rate = 4,305 / 109.25578 = 39.40 tokens/s. Prompt processing totaled 36.988 s. End-to-end generation including overhead averaged 25.04 tokens/s.

## Independent assessment

| Evidence | 1280 px | 390 px |
|---|---:|---:|
| Frozen withheld scenarios | [29/31](run-20261229T071847Z/hidden1280.json) | [29/31](run-20261229T071847Z/hidden390.json) |
| Fresh seven-name case | pass | pass |
| Fresh blank-name case | fail | fail |
| Additional decimal amount and net checks | 0/2 | 0/2 |

The same 31 assertions ran at each width. These are paired observations, not 62 independent tasks. Chromium used scripted DOM events, accepted confirmations and suppressed alerts. No browser exceptions were recorded in the frozen tests. Reload, deletion of duplicate descriptions, reset, literal markup, long descriptions, remainder allocation and six-way settlement passed the exercised scenarios. Physical touch interaction and exhaustive monetary correctness were outside the test.

1. [Source](run-20261229T071847Z/app/app.js) line 180 drops empty fields before validation. Q,,Z incorrectly creates a two-person group. The next seven-name check observed the same two balances. [Fresh sessions](isolate.py) confirmed the seven-name limit works. The original score is retained. Hidden controls could be invoked by the script, so later valid setup does not prove a user could recover without resetting.
2. Post-run code review prompted an additional browser test. The parser reads the fractional digits directly as cents. Input 1.5 produced 105 cents and balances of −53 and +53 instead of 150 and ±75. [Desktop](run-20261229T071847Z/decimal1280.json) · [Mobile](run-20261229T071847Z/decimal390.json). These exploratory results are separate from the frozen score. The isolation script ran twice, the second time repeating both invalid-name cases and adding currency checks. Both repetitions agreed.

## Context decision

An interrupted preflight left [a partial log](interrupted.log). The [completed preflight](preflight.json) verified 8,192 configured tokens and retrieved VIOLET from the beginning of 6,647 uncached prompt tokens in a repetitive fixture with 28.056 s prefill. Free VRAM sampled afterward was 407 and 710 MiB respectively, not a peak measurement. The largest actual turn used 1,425 + 1,953 = 3,378 tokens, leaving 718 within 4,096. The prior supervised trial peaked at 3,160. The tasks and controller differed. No quality or speed gain can be attributed to increased context. Keep 4K for daily use and 8K available for source-heavy repairs. No evidence here justifies 16K.

## Reproduction and verification

Use a fresh copy of the workspace with the same model and runtime paths, Python, nvidia-smi, Docker Desktop and the local image pinned in [sandbox.py](../workbench/sandbox.py). Preserve the original evidence first because preflight and grading write fixed filenames. From this directory run in order, replacing NEW_RUN with the newly created directory name.

~~~powershell
python -B runtime.py
python -B selftest.py --browser
python -B agent.py
python -B checks.py NEW_RUN
python -B audit.py NEW_RUN
python -B isolate.py NEW_RUN
~~~

[Audit](audit.py) checks the design file hashes, replays accepted writes and compares the saved files. [Preview verification](verify_preview.py) targets the original run. It checked the released inference port, served byte-identical assets on loopback, denied PLAN.md, shut down the preview and verified ZIP bytes. The launcher opens the browser automatically, which was not exercised. Browser tests ran separately in offline Docker. [Integrity manifest](SHA256SUMS.txt) covers the local trial files except itself.

**Next milestone** — give Qwen a copy of its submission and failing examples in one automated repair trial. Require the frozen workflows, isolated validation cases and unseen decimal variants to pass. Keep this baseline immutable.
