# Trial 04 | Numbered line replacement for autonomous Wayfare repair

**Experiment completed 2026-12-29 UTC. Acceptance failed.** Neither reported workflow was fully correct in the stopped build. Do not use it for real expenses. No human or external model edited the app or coached the run. No retry or rollback occurred.

[Protocol](PROTOCOL.md) · [Assignment](TASK.md) · [Controller changes](interface.diff) · [Runtime and design hashes](run-20261229T124144Z/design.json) · [Ledger](run-20261229T124144Z/ledger.csv) · [Source diff](run-20261229T124144Z/changes.diff) · [Stop](run-20261229T124144Z/end.json)

## Design and verification

Would requiring numbered replacements let Qwen apply both repairs? One new local session began from the same Trial 02 app and plan. Trial 03 already offered REPLACE. Trial 04 required it for all existing files, disabling exact-text patch, append and overwrite. New files could still use WRITE. Associated command descriptions changed. The interface permits any valid inclusive range including the entire file. The editor rejected invalid ranges and bypass attempts in [controls](control.py). The baseline score file, task, skills, runtime script and grading scripts matched Trial 03 byte for byte. The design arguments, image and sampling settings also matched.

Qwen4-35B-A3B UD-Q3_K_XL, b13743 CUDA 12.4, RTX 2070 SUPER and 2080, split 15,27, CPU expert weights on blocks 24–34, six threads, Q8_0 KV, 8192 context, seed 42, greedy, 2350 output cap. One stream, no prompt reuse or speculation. No live hints. The controller supplied automatic public diagnostics after each changed source revision. Offline non-root Docker Chromium ran with no network or host mounts. Withheld cases never entered the prompts. The third repeated command on unchanged files stops the run, as do seven consecutive non-writing turns or the 24-turn ceiling.

## Trajectory

| Turn | Observation | Public checks passed of 13 planned |
|---|---|---:|
| 1 | Read app.js from the unmodified baseline | 10 |
| 2 | Replaced lines 206–207. padEnd corrected tenths. | 12 |
| 3 | Replaced 14–21 with a parser, removing the end of save, clearStorage and state initialization. | 1 |
| 4–5 | Reread and replaced 12–14. Partially restored operation. | 7 |
| 6–9 | Three reads then a 2,021-token replacement of lines 1–233, the entire script. | 3 |
| 10–12 | Same read three times. Last two blocked. Automatic no-progress stop. | 3 |

All four edits applied. Trial 03 applied one of three. Mechanical edit success did not guarantee correct targeting. Audit replay reproduced every recorded revision hash. Only app.js changed. All 71 Trial 02 and 120 Trial 03 manifest entries were verified after the run.

## Independent grading

| Evidence | Public /13 | Original /31 | Isolated /4 | Decimal /11 | Passed /59 planned |
|---|---:|---:|---:|---:|---:|
| [Control](baseline/scores.json), desktop | 10 | 29 | 1 | 1 | 41 |
| [Trial 03](../repair03/run-20261229T121206Z/scores.json), each width | 11 | 31 | 4 | 1 | 47 |
| [Trial 04 final](run-20261229T124144Z/scores.json), each width | 3 | 14 | 4 | 7 | 28 |
| [Turn two](checkpoint02/scores.json), exploratory, each width | 12 | 29 | 1 | 11 | 53 |

The final score is the frozen harness output, not a reliable functional pass rate. At each width 54 records included three workflow errors, so only 51 of 59 planned assertions ran. Eight were skipped. The rewrite renamed expense and delete classes and replaced structured balance and transfer rows with paragraphs. Empty query results caused false positives for rejection and false negatives on valid trips. The two widths repeat the same scenarios. No post hoc rescoring. The controller never submitted a passing revision.

[Additional diagnostic probes](diagnose.py) at 1280 and 390 checked actual setup visibility, saved data, total and displayed balances without relying on changed row classes. Q,,Z started and persisted Q and Z on both revisions. Jo and Lee with Lee paying 1.5 saved 150 cents on both. Turn two displayed −75/+75 cents. The [final build](run-20261229T124144Z/finalcents390.png) displayed −75/+150 cents, violating zero sum. The rewrite credited the entire payment and skipped the payer's own share. It also changed rounding from whole-trip to per-expense. The final parser silently skips blank entries. The original two defects therefore had different outcomes at the parser level, while both end-to-end requirements remained unmet.

After stopping, the strongest public checkpoint was reconstructed from the archived second-turn bytes and unchanged seed files for separate grading. It passed all 11 withheld decimal assertions at each width. This selection was retrospective. It was never substituted for the final build or shown to the model.

## Measurement and interpretation

[Comparison CSV](comparison.csv) · [Progress](progress.log). Trial 04 ran 12:41:44.851–12:45:47.374 UTC, 242.523 s versus 141.760 s in Trial 03. Twelve versus nine turns. Input tokens 26,558 versus 19,960. Output 2,308 versus 508. Prefill 139.011 s, decode 62.733 s, aggregate decode 36.79 tokens/s, peak combined context 4,238. The rewrite accounts for 87.6% of generated tokens. Different output lengths and trajectories limit speed comparisons. One pair cannot establish a general interface effect.

**Next milestone** — test an automatic rollback rule that retains the last revision passing all previously green public checks and returns the regression evidence to the model. Preserve the same baseline, hidden tests and numbered interface.

## Reproduction

Use a fresh sibling copy in the same workspace with the prior trials and workbench, Docker image, local model and runtime available. Omit generated baseline and run folders in the new copy. Use Python 3 with Docker Desktop and the lab GPUs. From that directory run the following, substituting the new emitted run ID.

~~~powershell
python -B grade.py baseline
python -B control.py
python -B agent.py
python -B grade.py NEW_RUN
python -B audit.py NEW_RUN
python -B results.py NEW_RUN
~~~

The additional diagnosis and comparison scripts target the recorded trajectory. [Frozen ZIP](Wayfare-Trial04.zip) and [local preview](Start-Wayfare.cmd) are for failure inspection. Python on PATH serves loopback port 18995 until Ctrl+C. Static bytes, denied plan access, ZIP and release of the inference port were checked. Automatic browser opening was not exercised. Both servers exited.
