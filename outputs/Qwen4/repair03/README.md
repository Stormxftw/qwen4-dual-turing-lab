# Trial 03 | Can Qwen repair its own Wayfare submission?

**2026-12-29 UTC · Experiment complete · Acceptance failed · One of two defects repaired.** The frozen build still miscalculates amounts with a single fractional digit. Use synthetic data only.

[Protocol](PROTOCOL.md) · [Model brief](TASK.md) · [Design and command line](run-20261229T121206Z/design.json) · [Turn ledger](run-20261229T121206Z/ledger.csv) · [Source diff](run-20261229T121206Z/changes.diff) · [Stop record](run-20261229T121206Z/end.json)

## Method

One new session of Qwen4-35B-A3B UD-Q3_K_XL, initialized with a byte-verified copy of the five [Trial 02](../autonomy/README.md) files including the old plan. No prior conversation, human coaching during execution, manual edits, resumption or second attempt. The brief gave observed inputs and expected behavior. The model saw a fixed tool prompt, skills, markup, old plan, recent actions, last tool output and automatic public diagnostics. It could read and patch files, replace line ranges or run browser probes. Withheld outcomes never entered its prompts. A pre-run desktop negative control provided the initial public diagnostics. Every distinct edited app received fresh automatic tests.

Same b13743 CUDA 12.4 server, 2070 SUPER and 2080, split 15,27, CPU experts in blocks 24–34, six threads, Q8_0 KV, 8192 context, 2350 response limit, greedy seed 42, no prompt reuse or speculative decoding. Relative to Trial 02 the agent starts with files, uses a repair prompt, retains up to 10,800 characters of tool output and adds the reported symptoms to the submission gate. The original browser checks are preserved. Chromium ran in the same pinned offline, read-only, resource-limited Docker environment with no host mounts. The controller ran locally. Widths simulate viewports using scripted DOM interactions.

## Execution and failure analysis

12:12:06.234 to 12:14:27.994 UTC, 141.760 seconds including launch. Nine of 24 turns, five successful reads, two blocked reads and three patch attempts. Only one patch applied.

| Turn | Observed action and outcome |
|---|---|
| 1–2 | Read app.js. The [first patch](run-20261229T121206Z/turn-02/response.json) included proposed validation in the old-text block. Exact match failed. |
| 3–4 | Reread the file and replaced the correct block. Empty fields now cause rejection after trimming. Public score rose from 10 to 11 of 13. |
| 5–6 | Reread and [proposed right-padding fractional digits](run-20261229T121206Z/turn-06/response.json). The old-text block already assumed paddedCents existed. The [editor](run-20261229T121206Z/turn-06/tool.json) refused the mismatch and returned numbered source. No currency change reached disk. |
| 7–9 | Read lines 195–226. Repeated the turn-five read of lines 1–226 twice with unchanged files. The second occurrence was blocked and the third triggered the preregistered no-progress stop. No automatic submission. |

The currency proposal is consistent with correct tenths conversion. It was never executed. Both rejected patches conflated existing and intended code. The controller also discards earlier read content when a blocked command replaces the last tool result. The stop rule limited recovery. A single trajectory cannot distinguish how much each factor contributed.

## Independent grading of the stopped revision

| Workflow | Baseline 1280 | Final 1280 | Final 390 |
|---|---:|---:|---:|
| Public regression and reported cases | 10/13 | 11/13 | 11/13 |
| Original hidden tests | 29/31 | 31/31 | 31/31 |
| Isolated seven names, whitespace, leading and trailing blanks | 1/4 | 4/4 | 4/4 |
| Held-out mixed amounts, transfers, reload and deletion | 1/11 | 1/11 | 1/11 |
| **Total** | **41/59** | **47/59** | **47/59** |

[Control](baseline/scores.json) · [Final results](run-20261229T121206Z/scores.json) · [Grading code](grade.py) · [Desktop evidence](run-20261229T121206Z/1280) · [Mobile evidence](run-20261229T121206Z/390)

All expected assertions ran, with zero recorded browser errors. No expanded 390 baseline was run. The two final widths repeat cases. Assertions overlap and failures propagate. The seven-name case previously inherited the invalid group and passed in isolation even before repair. The six-point increase reflects one general fix. In the reported currency case, 1.5 still becomes 105 cents and produces balances of −53/+53 instead of −75/+75. In the new sequence, 0.1, 12.3, 2.09, 10, 0.9 and 7.00 should sum to 3239 cents. The app produced 3122 cents and retained that error after reload. Only the precision rejection count passed in that group.

## Timing and context

19,960 prompt tokens over nine requests, 508 generated tokens, 101.867 s prefill, 12.030 s decode. Aggregate decode = 508 / 12.030292 = 42.23 tokens/s. Prefill occupied 71.9% of wall time. Turn four used 3951 + 199 = 4150 tokens, 54 above 4096. Keep 8K for this workflow. There was no truncation or controlled 4K comparison. These are short tool commands, not sustained application generation.

## Verification and reproduction

Replaying the accepted edit reconstructed all recorded source hashes. Only app.js changed. All 71 Trial 02 manifest entries still match. [Preview](Start-Wayfare.cmd) uses Python on PATH and a separate loopback origin at port 18994. Press Ctrl+C to stop. The static server and [ZIP](Wayfare-Trial03.zip) served or contained the original stopped build bytes. PLAN.md returned 404 over HTTP. Automatic browser opening was not exercised. Both local servers exited.

In a fresh working copy with the same model, pinned Docker image, GPU runtime, Python and relative directories, archive the baseline folder outside the copy before regenerating it. The grader requires new output directories. Run from repair03, replacing NEW_RUN with the emitted folder. Preview scripts are pinned to this recorded run.

~~~powershell
python -B grade.py baseline
python -B agent.py
python -B grade.py NEW_RUN
python -B audit.py NEW_RUN
python -B results.py NEW_RUN
~~~

**Next milestone** — repeat from the original Trial 02 copy with the same tests and limits, changing only the edit interface to numbered line replacements for existing source. Measure successful edits, retries and independent acceptance. No changes to this trial.
