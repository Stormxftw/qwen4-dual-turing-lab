# Qwen4 on dual Turing | 28 December 2026

## Current milestone

Run Qwen4-35B-A3B Dynamic v3.5 locally on Joe's Windows machine. Repeat the existing scheduling prompt three times, test the JavaScript in isolated containers and leave a working launcher. Keep the Arete files unchanged. Vision, speculative decoding, context scaling and kernel changes are outside this baseline.

- [x] Identify the revision, hardware, runtime and test prompt.
- [x] Verify both shards against the pinned Hugging Face SHA-256 values.
- [x] Measure three requests and check the generated functions.
- [x] Confirm the launcher responds and releases the GPUs.

## Reproduce on this machine

From the arete-turing workspace root, use Python 3 and the existing [llama.cpp b13743 CUDA 12.4 runtime](../evidence/provenance/assets.json). Keep the lab directory structure. The weights live under work/models/UD-Q3_K_XL. To restore or recheck them use `python work/fetch-qwen.py` with the requests package installed. The download needs 30.88 GB on disk. Both shards are required. See the [pinned manifest](../../work/qwen-assets.json).

Open [Start-Qwen4.cmd](Start-Qwen4.cmd). Once ready, use http://127.0.0.1:18988/v1 with model ID qwen4-35b-a3b-ud-q3-k-xl. Stop with Ctrl+C. Stop other inference servers before testing. With Docker Desktop running and node:24-bookworm-slim cached locally, run the following in PowerShell.

~~~powershell
python -B .\outputs\Qwen4\baseline.py benchmark
~~~

The [runner](baseline.py) imports the existing [Arete harness](../Arete-Baseline.py) in its own process. The prompt, eight cases, telemetry and isolated grading stay identical. Each run writes a fresh evidence folder. One slot, 4096 context, q8_0 K/V, Flash Attention, 128 batch and microbatch, six CPU threads, greedy decoding, seed 42, thinking disabled, maximum 768 output tokens, prompt reuse disabled. This is a repeatability test of one task.

## Why this quant

The [Unsloth release](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) updates the [main shard on December 28](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/commit/4b81955692d2c1dfbdf5137e137e831f3955a75a). The 19.36 GB main shard exceeds the two cards' combined free VRAM even before runtime allocations. The separate [11.52 GB IQ4_NL lookup table](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/blob/main/engram/README.md) can be memory mapped. Mapped bytes need not all be resident in physical RAM. CPU and SSD performance can affect timing.

[Unsloth's evaluation](https://unsloth.ai/docs/basics/dynamic-3.0-ggufs/unsloth-dynamic-3.5-ggufs.md) reports the following scores. These are publisher measurements with much larger contexts. Recovery is their summary metric relative to official FP8. It is neither a probability of a correct answer nor a guarantee of unchanged quality.

| Quant | Recovery | Terminal-Bench 4.1 | DeepSWE | Aider |
|---|---:|---:|---:|---:|
| Official FP8 | 100% | 22.58 | 65.49 | 69.71 |
| UD-IQ2_XS | 93.35% | 17.74 | 58.85 | 65.14 |
| UD-Q3_K_XL | 96.15% | 16.67 | 64.60 | 67.14 |
| UD-Q4_K_XL | 97.08% | 19.11 | 64.52 | 66.81 |

Q3 is a compromise between the smaller IQ2_XS and the larger Q4_K_XL. The ranking changes by benchmark. This lab does not evaluate the publisher's reasoning-length claims.


## Measured results

[Runs and test output](evidence/20261228T170025.244789Z/runs.json) · [Generated function](evidence/20261228T170025.244789Z/answer-1.js) · [Server log](evidence/20261228T170025.244789Z/server.stderr.log) · [Memory samples](evidence/20261228T170025.244789Z/memory.jsonl) · [Launcher test](evidence/launcher.json) · [Download verification](../../work/qwen-download.log)

| Request | Prompt tokens/s | Decode tokens/s | HTTP seconds | Cases |
|---|---:|---:|---:|---:|
| First | 9.01 | 27.16 | 35.468 | 8/8 |
| Warm 1 | 147.61 | 36.80 | 12.453 | 8/8 |
| Warm 2 | 150.77 | 36.21 | 12.579 | 8/8 |

The first server start took 45.91 s. A separate launcher start took 15.83 s and correctly returned 52 for 37 + 15. Both servers were stopped. Each coding request used 183 uncached input tokens and generated 412 tokens. All three functions had identical SHA-256 hashes. The warm mean was 36.50 tokens/s and 12.516 s versus [Arete's earlier run](../Arete%20Lab%20Record.md) at 23.24 tokens/s and 18.844 s. Qwen finished about 34% sooner despite slower prompt processing. Different models, output lengths, tokenizers and desktop loads limit the comparison.

The runtime selected 16 layers on CUDA0 (2070 SUPER, 6247.77 MiB model buffers) and 25 on CUDA1 (2080, 6471.35 MiB). The fit report flagged 1 and 13 partial layers respectively. The 10986 MiB table used lazy reads and prefetch. Automatic fitting can change with free memory. Sampled total GPU memory used peaked at 7557 and 6750 MiB including other processes. Available host RAM fell to 0.29 GiB during inference. This leaves very little desktop headroom. The samples do not establish pagefile traffic.

Next milestone — compare a manual GPU placement against this baseline with the same weights and prompt. Measure available RAM, paging, latency and output equivalence before increasing context.

## Q4T-001 follow-up

[Experimental launcher instructions](study/RUN.md) · [Research report](study/REPORT.md) · [Reproduction protocol](study/methods.md). The stock launcher remains the fallback.

[Q4T-002 paired multi-task validation](Q4T-002/REPORT.md) · [Reproduce the experiment](Q4T-002/README.md)

[Q4T-003 fixed-token placement study](Q4T-003/REPORT.md) · [Reproduction guide](Q4T-003/README.md)

[Q4T-004 placement within and across formats](Q4T-004/REPORT.md) · [Methods](Q4T-004/README.md)

[Q4T-005 isolated CPU expert measurements](Q4T-005/REPORT.md) · [Reproduction guide](Q4T-005/README.md)

[Q4T-006 matched BF16 weights across IQ3_S and IQ4_XS](Q4T-006/REPORT.md) · [Reproduction and journal](Q4T-006/README.md)

[Q4T-007 recorded activation and expert-route replay](Q4T-007/REPORT.md) · [Reproduction](Q4T-007/README.md)

## Local launcher delivery

[Start-Qwen4-Turing.cmd](Start-Qwen4-Turing.cmd) had the fastest measured six-task run. [Start-Qwen4-Fast.cmd](Start-Qwen4-Fast.cmd) adds a GGUF layout check, GPU check and a real preflight request to the same placement. Wait for FAST READY. Both serve http://127.0.0.1:18988/v1 and use qwen4-35b-a3b-ud-q3-k-xl. Run only one at a time. [Measurements, failed candidates and reproduction](delivery/README.md).

## MTP fast profile and prompt caching (30 December 2026 rework)

[MTP fast profile report](rework/REPORT.md) - [Protocol](rework/PROTOCOL.md) - [MTP source notes](rework/analysis/mtp_notes.md). The earlier exact-match gate shelved MTP-3 at 65 tokens/s because one knife-edge `unpack` prompt flipped. On a new 20-task / 220-test functional suite, tuned and MTP-3 both scored 19/20 tasks and 218/220 tests (same single `addBinary` failure); MTP-3 cut suite wall from 109.4 s to 79.1 s and raised mean decode from 35.2 to 51.8 tokens/s. MTP-3 with F16 KV passed the archived six-prompt set functionally (52/52 tests) at 51.5 tokens/s.

[Start-Qwen4-MTP.cmd](Start-Qwen4-MTP.cmd) is the fast 4K interactive profile (MTP-3 + F16 KV). Keep [Start-Qwen4-Turing.cmd](Start-Qwen4-Turing.cmd) as the exact-output fallback. Greedy text can still differ on knife-edge prompts even when functional tests pass.

Prompt caching is the larger win for 8K agent work: replaying the archived four-call Pi repair session with `cache_prompt: true` cut uncached prompt tokens from 14,653 to 5,798, prefill time from 85.7 s to 29.1 s, and wall time from 112.6 s to 50.4 s at a 60.4% hit rate. Four of eighteen cached crossover turns produced different text, so a controlled agent trial is the next step before making caching the default.

## Separate runtime evaluation

[Benchmark report](engine/REPORT.md) - [Build and reproduce](engine/README.md) - [Lab launcher](Start-Qwen4-Lab.cmd). The earlier 50 tokens/s quality question is revisited by the 30 December [MTP fast profile](rework/REPORT.md); the engine report remains the record of its own runs.

[Supervised local app trial — Bench Repair](workbench/README.md) · [Launch the reviewed app](workbench/Start-Bench-Repair.cmd)

[Autonomous local app trial 02 — Wayfare](autonomy/README.md) · Demo only, one-decimal amounts are incorrect.

[Trial 03 — autonomous Wayfare repair](repair03/README.md) · One of two defects repaired. Demo only.

[Trial 04 — numbered line replacement](repair04/README.md) · Currency checkpoint passed, final regression and no-progress stop.

[Trial 05 — automatic rollback](repair05/README.md) · Both repairs passed 59/59 at each width. [Launch Wayfare](repair05/Start-Wayfare.cmd)

[Trial 06 — Binwise matched inventory repair](trial06-final/README.md) · A without rollback 37/37, B with rollback 22/37 per width. [Launch A](trial06-final/Start-Binwise-A.cmd)

[Trial 07 — editable failed drafts](trial07/README.md) · Wayfare 59/59 and Binwise 37/37 at each width. [Interactive replay](trial07/Replay.html)

## Current local coding harness

[Start Oppi on Binwise](oppi/Start-Oppi.cmd) · [Setup and Wayfare command](oppi/README.md) · [Oppi vs stock Pi](oppi/REPORT.md) · [Replay](oppi/Replay.html). Keep Trial 07 for protected draft tests.

[Work orders | Autonomous Pi and Oppi builds at 8K](workorders/README.md)
