# Trial 07 | Protected working copy with an editable failed draft

**2026-12-29 UTC. Both assignments passed.** One uninterrupted local session per original seed, no restarts, hand edits, checkpoint selection, hints or human actions inside either run. Qwen authored every submitted application change. The controller supplied the original brief, prior tool instructions, automatic public feedback and draft context. [Replay all 19 turns](Replay.html) · [Protocol](PROTOCOL.md) · [Comparison](comparison.csv)

## Question and method

Can a local model retain passing behavior while inspecting and repairing a failed edit? Fixed order Wayfare then Binwise. Same task-specific source, model, skills, runtime arguments and grader files as [Trial 05](../repair05/README.md) and [Trial 06](../trial06-final/README.md), verified against archived designs. We reused the frozen starting public reports. Neither new session received prior model exchanges, reference solutions, hidden grades or messages from the other session. Both processes stopped before post-run grading. Historical comparisons use the same two assignments at different times, with no randomization or replications.

Qwen4-35B-A3B UD-Q3_K_XL via b13743 CUDA 12.4 on RTX 2070 SUPER and RTX 2080, split 15,27, CPU expert weights on blocks 24–34, six threads, Q8_0 KV, 8192 context checked live. Greedy seed 42, reasoning disabled, prompt reuse off. Prompt guard 5500 before template, response cap 2350, maximum 24 turns. The earlier networkless non-root Docker Chromium harness and pinned image were retained. Scripted desktop and mobile widths are paired observations, not physical devices or independent samples.

[Runner](runner.py) · [Draft management](draft.py) · [Controls](controls.log). Each edit is staged and evaluated against the current protected public passes, error and layout conditions. No loss permits promotion even on ties. A regression leaves the accepted files intact and activates one rejected draft. Until discarded or rechecked, normal file tools target that draft. The controller includes a unified diff (up to 2600 characters) and lost checks in every draft prompt. DIFF and WORKING allow further inspection. A corrective edit can promote the entire draft. A still-regressive correction restores the protected state. Preflight used historical rejected edits to test separation, diff, read and promotion/restore branches. No on-disk protected app was replaced by a failing draft during either run.

## Wayfare

[Design](Wayfare/design.json) · [Ledger](Wayfare/ledger.csv) · [Changes](Wayfare/changes.diff) · [Scores](Wayfare/scores.json)

13:27:42.192 to 13:31:14.911 UTC. Initial 10/13 public. Turn 2 fixed currency parsing, reaching 12/13. Turn 3 removed the working cents calculation. Turn 8, 10 and 12 edits targeted the creditor sort instead of the validation handler. Each failed revision was isolated. Qwen explicitly discarded all four on turns 4, 9, 11 and 13. Turn 14 requested lines 1–225. Turn 15 corrected the actual validation block at line 180 and triggered automatic submission.

Both widths passed 13/13 public, 31/31 prior hidden, 4/4 isolated validation and 11/11 mixed currency checks. The total is 59/59 at each width. Six additional checks per width verified the setup and storage after Q,,Z and Jo,Lee,jo, plus correct 150 cents and ±75 balances. Source review found redundant validation and an early in-memory state assignment before the original duplicate checks. In the tested invalid cases no trip was saved. Preserved as submitted.

Trial 05 immediate rollback also passed in five turns and 112.249 s. Trial 07 took 15 and 212.719 s. The first two prompts and responses matched. The third user message already differed in one action-history label (promote versus ok) before any draft was exposed. Do not attribute the extra turns solely to draft handling. No rejected Wayfare revision was promoted.

## Binwise

[Design](Binwise/design.json) · [Ledger](Binwise/ledger.csv) · [Draft diff](Binwise/turn-02/candidate.diff) · [Read result](Binwise/turn-03/tool.json) · [Correction](Binwise/turn-04/response.json) · [Scores](Binwise/scores.json)

13:31:15.218 to 13:32:35.657 UTC. The first two model requests and replies matched Trial 06 B and the turn-two candidate was byte-identical. The two arithmetic corrections arrived with an extra closing delimiter. Browser startup failed, generating four workflow errors and no passes. Ten protected passes remained. Qwen requested draft lines 68–80, saw consecutive closing delimiters, replaced line 78 with render() and promoted the corrected draft. The final script exactly matches Trial 06 A, including its redundant second render. It allows exact depletion and reverses the signed movement.

Each width passed 13/13 public, 11/11 mixed ledger, 8/8 boundary and 5/5 invalid quantity checks, 37/37 total. The extra depletion, reload, undo and saved ledger scenario passed 4/4 per width. Trial 06 B immediate rollback stalled with 22/37. Trial 06 A without rollback passed in 77.659 s, compared with 80.439 s here. This is one observed recovery with protection, not an established speed or reliability advantage.

## Interpretation and evidence

[Raw action log](progress.log) · [Supplementary diagnostics](supplementary.log) · [Audit code](audit.py) · [Viewer generator](viewer.py). A draft diff appeared in four Wayfare and two Binwise requests. Neither model invoked DIFF or WORKING separately. Only Binwise used the corrective edit. We cannot isolate the effects of diff visibility, draft access, automatic instructions and action history. No claim of model learning or broad superiority follows. The live run tested explicit discard and successful correction. The unsuccessful correction fallback was checked in controls only.

Wall times include model launch and public testing, exclude post-run grading. Tokens/s divide summed generated tokens by aggregate decode seconds. Peak combined context was 4049 and 2151 respectively. Both fit under 4096 observed tokens. The experiment used 8192 throughout and did not compare context sizes.

## Run and reproduce

Use [Wayfare](Start-Wayfare.cmd) on port 19001 or [Binwise](Start-Binwise.cmd) on 19002 with Python on PATH. Both are separate loopback origins. Ctrl+C stops the preview. For Wayfare try Jo,Lee with 1.5 paid by Lee. For Binwise issue four Tape units, reload and undo. Preview HTTP and both ZIP files matched submitted bytes. Automatic OS browser opening was not tested. Replay is standalone and passed an offline Chromium check for all 19 selectable turns, the Binwise diff and prompt. Both preview servers and model processes exited.

Use a clean sibling folder with only the top-level scripts and protocol, leaving earlier archives, workbench, local model, Python 3.12, NVIDIA drivers and pinned Docker image available. Preserve the original trial directory. No overwriting of existing run folders. Execute in order.

~~~powershell
python -B controls.py Wayfare
python -B controls.py Binwise
python -B pair.py
python -B audit.py Wayfare
python -B audit.py Binwise
python -B probe.py Wayfare
python -B probe.py Binwise
python -B viewer.py
python -B verify.py
~~~

**Next milestone** — compare editable drafts with and without automatic diff injection on the same failed Binwise checkpoint. Hold all other feedback and labels constant to measure whether the diff adds value beyond being able to read the draft.
