# Qwen4 local harness comparison | Oppi and stock Pi

**2026-12-29 UTC · Both tasks passed under both harnesses.** Oppi is selected for the new project launcher. The measured benefit is lower total input on these tasks. A four-second difference across a single pair of tasks is too small to establish faster execution. No quality gain was measurable at this ceiling.

[Setup and launch](README.md) · [Offline replay](Replay.html) · [Ledger summary](comparison.csv) · [Binwise protocol](PROTOCOL.md) · [Wayfare extension](WAYFARE.md)

## Question and prior evidence

Does the current Hugging Face Oppi plugin improve local repair outcomes or reduce the resources needed per successful task? [Hugging Face's release report](https://huggingface.co/blog/harness-hub/introducing-oppi-a-pi-plugin-optimized-for-the-har) found a 3.3 percentage point resolve-rate increase on Qwen4-35B-A3B at high effort with about 36% higher per-trial cost. Development used trajectories from the evaluation tasks. That result cannot be transferred to local quantized, thinking-disabled inference. [Official extension source](https://github.com/huggingface/oppi/blob/75244224628a5881d79fd652ff1b0133a7308c80/extension/oppi.ts).

## Method

Oppi commit 75244224628a5881d79fd652ff1b0133a7308c80, latest HEAD checked twice. Both arms use Pi 1.12.0, current npm release at execution. The published Pi 1.2.0 image was built for fallback and not scored. The global Pi remains 1.5.0. Node 24.22.3 ran the actual Pi CLI with either the explicit Oppi extension or stock four tools. Installed extension and lock hashes matched inside and outside the image. A simulated read verified each harness before real model runs. All scored tool calls came from local inference.

Fresh model server, offline disposable agent and original files per arm. Same locally tuned llama.cpp b13743 CUDA 12.4, Unsloth Qwen4-35B-A3B UD-Q3_K_XL, 2070 SUPER and 2080, layer split 15,27, CPU expert blocks 24–34, six CPU threads, batch and microbatch 128, Q8_0 K/V, 8192 context, greedy seed 42, no thinking, no prompt cache, 2350 output cap. Original app brief plus identical terminal/file instructions within each pair. No personal Pi configuration, external model, manual corrections or hidden feedback. Pi controlled conversation, tools and context. A local text-only relay normalized message arrays and translated nonstreamed local replies to the CLI stream interface. All model actions used the same offline boundary. The agent had native shell access within an empty disposable task environment. Oppi used a 45-second default shell timeout and 3500-character shell output cap. The effect of settings is bundled with the extension.

Each arm had up to 24 requests. At subsequent request boundaries or exit the lab scored changes to collected files. Passing 13 public checks and viewport checks automatically stopped the CLI before another inference request. Tool batches can contain several changes. The lab graded both stopped apps per pair independently using the prior frozen suites. This is a supervised harness experiment with zero in-run human guidance. The lab supplied the acceptance gate. No claim that the model authored the tests or would stop at the same time unaided. Trial 07's protected drafts were deliberately excluded from both arms. The stock Pi arm isolates the plugin configuration better than comparing to a prior custom controller.

## Results

| Task and order | Calls | Input | Output | Peak tokens | Prompt seconds | Decode seconds | Wall seconds | 1280 / 390 checks |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Binwise 1 Oppi | 3 | 4966 | 270 | 2657 | 35.557 | 6.600 | 70.610 | 37/37 both |
| Binwise 2 Pi | 3 | 5933 | 261 | 2872 | 37.622 | 6.354 | 71.312 | 37/37 both |
| Wayfare 1 Pi | 5 | 16297 | 574 | 5050 | 79.856 | 14.035 | 121.781 | 59/59 both |
| Wayfare 2 Oppi | 5 | 13869 | 805 | 6295 | 71.159 | 20.260 | 118.406 | 59/59 both |

[Binwise Oppi](pair02/Oppi/scores.json) · [Binwise Pi](pair02/Pi/scores.json) · [Wayfare Oppi](pair03/Oppi/scores.json) · [Wayfare Pi](pair03/Pi/scores.json). All scheduled checks executed. Widths repeat related cases and do not multiply the number of independent tasks. Each repair succeeded on the first observed edit snapshot. Oppi and Pi both used one multi-edit on each app. Both Binwise diffs correct the comparison and inverse signed movement. Both Wayfare diffs reject blank names and right-pad tenths. No selector changes or test-specific branches observed. See [Binwise Oppi diff](pair02/Oppi/changes.diff) and [Wayfare Oppi diff](pair03/Oppi/changes.diff).

Relative to Pi, total input fell from 22230 to 18835 (−15.3%), generated tokens rose from 835 to 1075 (+28.7%), total tokens fell from 23065 to 19910 (−13.7%). Both required eight requests. The first request was 468 tokens smaller with Oppi on each task. On Wayfare, Oppi also read style.css and reached a higher peak than Pi. No evidence of context exhaustion. Aggregate prefill dropped from 117.478 to 106.716 s, while decode increased from 20.389 to 26.860 s. Wall time including launch and public checks, excluding independent grading, fell from 193.093 to 189.016 s (−2.1%). Ordered runs, very small sample, brief tasks and startup variability preclude statistical claims. These figures measure task resource use, not a GPU kernel improvement or money saved.

Exploratory historical comparison: Trial 07 scored the same and took 80.439 s for Binwise and 212.719 s for Wayfare. The different tools, prompts, recovery and test cadence confound that comparison. Both new harnesses bypassed the repeated edit failures previously observed on these fixtures. This does not establish that Oppi would recover better after failure.

## Exclusions and integrity

The initial relay attempt [pair01](pair01.log) stopped before inference on Pi's text-block array. [Normalization](text_blocks.py) was checked against the archived request and mock tool messages, rejecting unsupported media. The first Wayfare launch encountered a Python helper import before server startup. The [earlier runner](pair02/lab.py) is preserved with the Binwise evidence. Only the browser import changed in the scored Wayfare runner. The audit handles Windows paths, checks the captured design hashes, final source files, sampling and tool settings and ledger sums. Original responses, tool events, timestamps and prompts remain in each arm's directory. Local HTTP relay port 18988 was released, and the replay's task switch, both turn counts, prompt and diff views passed an offline Chromium check.

**Next milestone** — run a blinded new multi-file repair assignment with paired repeats, including a failing intermediate edit, to test recovery beyond these two saturated benchmarks.
