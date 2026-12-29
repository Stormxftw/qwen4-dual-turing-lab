# Work orders | 29 December 2026

**Outcome — two autonomous builds, zero complete passes.** Stock Pi finished 36.328 seconds sooner. Both exhibited the same two defects. Use synthetic data only. A clerk could undercharge customers.

## Inspect the experiment

Launch [Pi](Start-Pi.cmd) or [Oppi](Start-Oppi.cmd) on Windows with Python 3 on PATH. Keep the terminal open and use Ctrl+C to stop. The previews use separate browser storage at 127.0.0.1 ports 19011 and 19012. Try a $18.25 part plus 1.5 hours at $60, expect $108.25, edit status and reload. [Pi mobile example](build/Pi/demo390.png) · [Oppi mobile example](build/Oppi/demo390.png). Open [Replay](Replay.html) locally to compare each actual model input, response and tool sequence. [Brief](TASK.md) · [Frozen protocol](PROTOCOL.md) · [Controls](control.log) · [Measurements](comparison.csv).

## Paired observation

One blank directory per arm, Pi first. Both wrote HTML, CSS, JavaScript and instructions in four write calls. No human hints, changes, retries or manual selection. The harness supplied automatic public feedback and submitted both. Neither had to repair a reported failure. Withheld grading started after both sessions ended.

|Measurement|[Pi](build/Pi/ledger.csv)|[Pi with Oppi](build/Oppi/ledger.csv)|
|---|---:|---:|
|Session wall seconds including startup and checks|188.125|224.453|
|Prompt processing seconds|63.942|62.303|
|Decode seconds|96.797|134.308|
|Total prompt tokens across calls|13,109|13,080|
|Generated tokens|3,586|4,977|
|Largest single prompt + generation|5,181 + 292|5,753 + 678|
|1280 px assertions and width gate|48/48 pass|48/48 pass|
|390 px assertions and width gate|48/48 fail width|48/48 fail width|
|Exploratory decimal checks per width|4/6|4/6|

Oppi used 468 fewer prompt tokens on call one. By call four its prompt was 572 tokens longer. Summed savings were 29 tokens (0.22%). Oppi generated 1,391 more tokens and spent 37.511 more seconds decoding. Aggregate decode rates were 37.05 and 37.06 tokens/s respectively (output divided by decode seconds). The peak observed totals occupied 66.8% and 78.5% of 8,192. Cumulative input counts include repeated history. One fixed-order pair cannot establish a harness advantage, statistical equivalence or a safe larger context. Widths are repeated measurements of the same submissions.

## Failure analysis

1. [Pi scores](build/Pi/scores.json) and [Oppi scores](build/Oppi/scores.json) show 15 public and 33 withheld assertions executed per width, zero skipped and zero workflow exceptions. Editing a description to 110 uninterrupted X characters expanded the mobile viewport to 1,063 and 1,025 CSS pixels respectively. The in-page fit assertion compared scroll width with an already expanded innerWidth. The independent 390 px gate caught both. Ordinary two-order demos fit both widths and passed 3/3 checks each.
2. Both [Pi](build/Pi/app/app.js) and [Oppi](build/Oppi/app/app.js) add Number.EPSILON before scaling a binary floating-point sum by 100 and rounding. This does not reliably correct half-cent ties. In the separate [decimal probe](supplemental.py), $10 + 0.5 × $0.15 yielded $10.07 instead of $10.08. $4 + 0.5 × $0.03 yielded $4.01 instead of $4.02. Python Decimal with ROUND_HALF_UP supplied the reference. Both widths reproduced both errors. [Raw results](supplemental.log). This probe was exploratory and did not change the original scores.

Both supplied run and test instructions. Source review found local scripts and browser storage. Pi escaped record text when building markup. The literal input probe passed for both. This review does not certify production safety. No app source was corrected. The replay generator required a Windows text encoding correction after grading. The offline viewer exposed all eight turns and the Oppi system prompt. Both preview servers and ZIP contents matched the frozen files.

## Reproduction and provenance

Windows, RTX 2070 SUPER and RTX 2080, Qwen4-35B-A3B UD-Q3_K_XL, llama.cpp b13743 CUDA 12.4, layer split 15,27, expert weights in blocks 24–34 on CPU, six threads, Q8_0 K and V. Pi 1.12.0 and Oppi 7524422 in the same offline image. One fresh server per arm. Greedy seed 42, thinking and prompt caching disabled. [Pi design](build/Pi/design.json) · [Oppi design](build/Oppi/design.json) · [runtime](../tuned.py) · [image instructions](../oppi/README.md). Each turn directory contains the actual request and response. Snapshots record changed source at request boundaries or exit.

From this directory run Python 3.12 with python -B audit.py to check task, source hashes, runtime parity, timings and totals. Run python -B verify.py to check previews and recreate the two ZIPs. The audit rewrites comparison.csv. To repeat inference use a disposable copy of the lab with a fresh workorders directory containing the scripts, bridge.cjs, TASK.md and PROTOCOL.md only. Retain sibling directories, the model and runtime as in the [baseline](../README.md). Docker Desktop must have the exact images pinned in bridge.py and offline.py. Run python -B lab.py then python -B audit.py, python -B replay.py and python -B supplemental.py. Record changed dependencies as a separate replication. The runner refuses an existing build directory.

## Next experiment

Freeze each submission as a repair fixture. Expose one mobile and one rounding failure, withhold different examples and measure autonomous repair without regressions at 8K. Larger context and KV cache serving remain separate research questions.
