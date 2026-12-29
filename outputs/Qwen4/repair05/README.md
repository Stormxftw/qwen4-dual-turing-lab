# Trial 05 | Autonomous repair with regression detection and rollback

**2026-12-29 UTC · Acceptance passed.** Qwen repaired both reported Wayfare bugs in one unattended session. It generated three candidate edits. Two were retained, one was rejected automatically. No human or outside model edited the application, coached the agent, selected a checkpoint or restarted the run.

[Launch on Windows](Start-Wayfare.cmd) · [Original final ZIP](Wayfare-Trial05.zip) · [Desktop](run-20261229T125527Z/1280/demo.png) · [Mobile](run-20261229T125527Z/390/demo.png)

With Python on PATH, launch the command file. The preview uses a fresh browser origin at http://127.0.0.1:18996/ and does not migrate older trials. Q,,Z should leave setup visible. Start Jo,Lee and add Ride for 1.5 paid by Lee. Expect $1.50 total, Jo −$0.75, Lee $0.75. Refresh to verify persistence. Reset clears the trip. Ctrl+C stops the preview. Static hosting and ZIP contents were verified byte for byte. Browser auto-opening was not exercised. The preview and model server exited.

## Research question and controls

Can preserving passing public checks help a local model finish both repairs without intervention? [Preregistered protocol](PROTOCOL.md) · [Brief](TASK.md) · [Agent changes](interface.diff) · [Decision rule](guard.py) · [Run design and exact runtime arguments](run-20261229T125527Z/design.json)

One fresh copy of Trial 02 verified against its original five hashes. Compared with Trial 04, keep the prompt, skills, numbered replacement interface, public and withheld cases, environment and stopping rules fixed. Only the regression intervention and associated logging changed. No training. Qwen4-35B-A3B UD-Q3_K_XL on RTX 2070 SUPER and RTX 2080 via b13743 CUDA 12.4, layer split 15,27 with expert blocks 24–34 on CPU, six threads, Q8_0 KV, flash attention, batch and microbatch 128, one stream, 8192 context, greedy seed 42, no prompt reuse, 2350 output cap. Maximum 24 turns, stop on third identical action at unchanged state, seven consecutive nonwriting turns or automatic submission. Browser workflows ran in non-root networkless Docker with a read-only root, resource limits and no host mounts. Chromium's internal sandbox was disabled inside the container. No model shell access.

Each changed source is tested in staging. Compare passing assertions by workflow and name with the retained set. Losing any prior pass, including a skipped check, a browser error or width overflow rejects the edit. Files and numbering revert, and the next request receives automatic diagnostics. A tie with no loss is allowed. Rollbacks count as nonwriting turns. Submission still requires all 13 public assertions, no errors, width checks and docs. Only public results enter model decisions. The pre-run desktop control used the full grading suite to confirm the original score. No held-out scores or answers appeared in model messages.

[Controls](control.log) replayed Trial 04 outcomes, accepting turn two and rejecting the three later regressions. A same-score substitution, a browser error and mobile overflow triggered rejection. The starting scores matched Trial 04 byte for byte.

## Trajectory and provenance

[Progress](progress.log) · [Per-turn ledger](run-20261229T125527Z/ledger.csv) · [Replay](replay.log) · [Source diff](run-20261229T125527Z/changes.diff) · [End record](run-20261229T125527Z/end.json)

| Turn | Action | Candidate | Retained |
|---|---|---:|---:|
| 1 | Read original JavaScript | — | 10/13 |
| 2 | Replace 206–207, right-pad the fractional part | 12/13 | 12/13 |
| 3 | Replace 14–21, breaking trip startup | 1 pass, 7 records | 12/13 |
| 4 | Read current lines 1–225 after rollback | — | 12/13 |
| 5 | Replace line 180, reject empty trimmed fields | 13/13 | 13/13 |

Requests and generated message contents matched Trial 04 through turn three. The [rejected candidate](run-20261229T125527Z/turn-03/app.js) reproduced the earlier destructive edit. [Decision](run-20261229T125527Z/turn-03/decision.json) recorded loss of all 12 previously green checks plus a browser error. Its one apparent pass did not compensate. Trial 04 retained the damage. Trial 05 retained the currency fix. The next request differed and the model subsequently repaired the remaining defect. The final edit duplicated the existing 2–6 count guard. This is redundant and was deliberately preserved. No test-specific branches or selector changes were found. Only app.js changed.

## Independent results

| Suite | Trial 02 control 1280 | Trial 05 1280 | Trial 05 390 |
|---|---:|---:|---:|
| Public, rerun | 10/13 | 13/13 | 13/13 |
| Original hidden | 29/31 | 31/31 | 31/31 |
| Isolated validation | 1/4 | 4/4 | 4/4 |
| Decimal sequence | 1/11 | 11/11 | 11/11 |
| Total | 41/59 | 59/59 | 59/59 |

[Control](baseline/scores.json) · [Final scores](run-20261229T125527Z/scores.json) · [Direct browser probes](diagnostic.log). All planned checks executed, with no workflow errors or reported overflow. The widths repeat the same cases in scripted Chromium, not independent tasks or physical devices. The 46 withheld assertions per width include reload, deletion, settlement, six-way rounding, validation and a mixed sequence totaling 3239 cents. Additional probes outside scoring verified that invalid groups stayed on setup and were not saved. A one-decimal amount stored 150 cents and displayed balances of −75 and +75 cents. Both widths passed all five direct checks. Turn two still failed both blank-name probes, as expected.

## Resource use and limitations

[Comparison CSV](comparison.csv). 12:55:27.015–12:57:19.264 UTC, 112.249 s including startup and automatic public checks, excluding post-run grading. Five turns, 11,855 prompt tokens across calls, 255 generated. Peak prompt plus reply 3,984. Prefill 68.632 s, generation 6.274 s, aggregate 255 / 6.274242 = 40.64 tokens/s. Trial 04 took 242.523 s and generated 2,308 tokens before stalling. Different trajectories and short outputs preclude an inference speed claim. Trial 04 recorded 28 passes of 59 planned with missed assertions and unreliable selectors. This paired trace documents a specific recovery, not a general effect size. A public-pass guard can miss untested regressions and reject necessary transient failures.

## Reproduction

Use a fresh sibling copy of the scripts, protocol, task and skills alongside the archived trials, workbench and model paths with Python, Docker Desktop, the pinned image and lab runtime available. Omit generated baseline and run directories from the copy. Substitute the new run ID below. Preview, comparison and supplementary diagnostics target the recorded paths or trajectory.

~~~powershell
python -B grade.py baseline
python -B control.py
python -B agent.py
python -B grade.py NEW_RUN
python -B audit.py NEW_RUN
python -B replay.py NEW_RUN
python -B results.py NEW_RUN
~~~

Replay verified staged and retained files against raw model replies, including the rejected edit. Manifests from Trials 02, 03 and 04 matched all 71, 120 and 225 entries. [Trial 05 manifest](SHA256SUMS.txt) excludes itself.

**Next milestone** — compare rollback enabled and disabled on one fresh, previously unseen repair task with fixed tests and matched settings.
