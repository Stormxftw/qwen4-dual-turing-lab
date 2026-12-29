# Bench Repair | Supervised local coding trial

**Outcome — working supervised submission.** Qwen authored the app from a blank directory. The first build passed the ordinary workflow. Two review findings required model-authored corrections. The final app passed 28 checks at each of two Chromium viewport widths. The supervisor provided the brief, sandbox, tool interface, test fixtures, feedback, launcher and grading. The supervisor wrote no application source.

[Launch Bench Repair](Start-Bench-Repair.cmd) · [Static app archive](Bench-Repair.zip) · [Final source](trial-20261229T012641Z/app/) · [Turn ledger](trial-20261229T012641Z/ledger.csv) · [Hashes](SHA256SUMS.txt)

![Qwen app with synthetic tickets](trial-20261229T012641Z/final/preview1280.png)

## How to use the app

On this machine double-click Start-Bench-Repair.cmd. It runs a Python loopback server and opens http://127.0.0.1:18992/ in your default browser. Press Ctrl+C in that terminal when finished. Neither Docker nor the model is required for the preview. The Python server returned byte-identical files and rejected an unrelated file request during verification. The automatic browser-opening step was not exercised on the desktop.

For a demo, enter a customer, device and price, then save, edit the ticket to Ready and refresh. Records stay in this browser profile on this origin. Use sample records. Clearing site data loses them. No accounts, synchronization, backup or production data controls. The standalone zip includes Qwen's unmodified HTML, CSS, JS and usage notes. Prefer a stable HTTP origin for storage.

## Design and boundaries

[Protocol](PROTOCOL.md) · [Task](TASK.md) · [Skills](SKILLS.md) · [Recorded setup](trial-20261229T012641Z/design.json)

On December 29, 2026 UTC, trial-20261229T012641Z used the original optimized Turing preset, Qwen4-35B-A3B UD-Q3_K_XL on RTX 2070 SUPER and RTX 2080 with CPU blocks 24–34, six threads, 4096 context, temperature zero and seed 42. No drafting, external inference or downloaded dependencies. We supplied explicit selectors and file names so a grader could test behavior. This is a small frontend application benchmark. It cannot establish competence on unfamiliar frameworks, backends or larger repositories.

The host [agent](agent.py) submitted compact tool prompts to loopback llama-server. It made 24 local calls with 28,760 prompt tokens and 5,044 generated tokens. Measured action time including tools was 309.74 s, excluding model startup. The complete trial took approximately 5 minutes 35 seconds from launch. Each turn preserves request.json, response.json, tool.json and any model-written file revision. The plan and bounded history provided continuity across the short context. Read, write, append, exact patch, list, skill retrieval, browser check, custom JS probe, test and submission were available. Qwen used the bundled checks, not independent authored tests. Screenshots were inspected by the supervisor. The text model received structured browser results.

[sandbox.py](sandbox.py) sends data via stdin to a pinned, already installed Docker image. The agent cannot issue shell commands. Only six literal filenames are accepted. Model-generated JS executes in Chromium in disposable unprivileged containers with no external network, no host mounts, no Docker socket, read-only root, temporary storage, capability removal, CPU/memory/PID limits and timeouts. The browser's own sandbox is disabled inside Docker for compatibility. This is process containment for the trial, not a hardened hostile-code service. The Qwen process runs locally outside the browser container.

## Chronology and interventions

- Turns 1–4 created a plan and all three executable files. Turn 5 passed the public smoke check. Turn 6 wrote usage notes. The plan duplicated text and included a stray model marker. It is archived separately from the distributed app.
- Turns 7–10 repeated successful checks. The [initial snapshot](trial-20261229T012641Z/initial/) was preserved. The initial evaluator mistakenly accepted a mobile viewport expanded to 739 px because it compared layout width only to the browser's expanded inner width. We corrected the test to compare against the requested width and added a quoted-name accessibility test after source review. Both snapshots were then graded with the same revised checks. These two checks are exploratory follow-ups.
- Turn 11 onward included supervisor feedback about broken accessible names and overflowing mobile text. Turn 14 repaired escaping. Three patch attempts failed the unique-match requirement and one action was malformed. No changes were accepted from failed actions. The supervisor reminded Qwen which changes had saved and how to append CSS. Turns 19–20 added wrapping rules. Some CSS is redundant. Turns 21–23 repeated checks before explicit acceptance prompted DONE at turn 24. The exact interventions are preserved in the request files and review1.txt through review3.txt plus supervisor.txt in the trial folder.
- Final handoff verified the saved artifact hashes against the last agent state and the zip against the final model files. The inference and temporary preview servers were closed.

| Independent browser run | Desktop 1280 | Mobile 390 |
|---|---:|---:|
| First version, rescored | [27/28](trial-20261229T012641Z/before-review/test1280.json) | [26/28](trial-20261229T012641Z/before-review/test390.json) |
| Final | [28/28](trial-20261229T012641Z/final/test1280.json) | [28/28](trial-20261229T012641Z/final/test390.json) |

The 28 checks repeat at two widths. They test empty state, labels, validation, cent arithmetic, CRUD, reload persistence, combined filters, global totals, filtered deletion, text escaping and page fit. Browser drivers used DOM input events and clicks in headless Chromium, without physical-device or screen-reader verification. [Mobile preview](trial-20261229T012641Z/final/preview390.png). The model repeated a successful tool call and needed direct review and stopping guidance. The result supports supervised use for a constrained static app.

## Reproduce

From this directory use Python 3.12, Docker Desktop with the pinned local toolchain image and the original model installation. The archived assessment can run without a loaded model. Regrading writes new screenshots and results, so use a copy to preserve the manifest.

~~~powershell
python -B sandbox.py
python -B assess.py trial-20261229T012641Z --initial
python -B assess.py trial-20261229T012641Z
python -B ledger.py trial-20261229T012641Z
~~~

To start another empty trial, stop other users of port 18988, then run python -B agent.py. Each run creates a timestamped directory. Follow stdout. A supervisor may supply plain text in supervisor.txt inside that new directory. Do not put secrets into the trial. All inputs are logged. Agent runs stop at DONE or 26 turns. The supplied preview points to this archived submission.

**Next milestone.** Repeat on a fresh app brief with the same tools and an automatic stop for repeated identical tool successes, measuring how far Qwen gets without corrective hints.
