# Qwen4 | Separate llama.cpp runtime and the 50 tokens/s milestone

**Decision — retain [Start-Qwen4-Turing.cmd](../Start-Qwen4-Turing.cmd).** The fastest candidate cleared the throughput threshold on every measured request but broke a tested function. No candidate passed all release conditions. The original release, launchers, weights and 4,096 context remain intact.

[Lab journal and methods](journal.md) · [Raw comparison](comparison.csv) · [Artifact checksums](SHA256SUMS.txt) · [Reproduction](README.md)

![Nine single-stream measurements](comparison.png)

## Results

One warm scheduling request excluded per launch. Six uncached coding requests per row. All figures are measured on the same dual-Turing host. Exact counts compare generated content against the frozen Turing answers. HTTP elapsed time is for the six requests combined. The last column counts isolated JavaScript examples.

| Runtime and trial | Mean tok/s | Pooled tok/s | Slowest tok/s | HTTP s | Exact | Tests |
|---|---:|---:|---:|---:|---:|---:|
| [Turing reference](20261229T003745Z-stock/) | 43.39 | 42.99 | 40.91 | 31.10 | 6/6 | 52/52 |
| [Custom active-expert CPU kernel](20261229T003627Z-fast/) | 41.15 | 40.98 | 37.74 | 32.76 | 5/6 | 52/52 |
| [Rebuilt server, release CPU, CUDA stream option](20261229T003901Z-streams/) | 41.45 | 41.54 | 39.53 | 32.15 | 6/6 | 52/52 |
| [5/8 n-gram lookup](20261229T004014Z-lookup/) | 36.46 | 35.12 | 30.77 | 37.11 | 5/6 | 52/52 |
| [MTP 2, 13 host blocks](20261229T004158Z-mtp13/) | 63.00 | 61.76 | 55.30 | 24.64 | 3/6 | 49/52 |
| [MTP 2, draft experts on CPU](20261229T004310Z-head/) | 59.96 | 58.70 | 55.82 | 25.38 | 3/6 | 49/52 |
| [MTP 1, draft experts on CPU](20261229T004407Z-single/) | 52.64 | 51.08 | 46.24 | 27.26 | 4/6 | 49/52 |
| [MTP 3, draft experts on CPU](20261229T004505Z-three/) | 65.43 | 64.77 | 59.36 | 22.84 | 4/6 | 49/52 |
| [MTP 2 with custom CPU kernel](20261229T004557Z-combined/) | 57.46 | 57.03 | 52.23 | 26.02 | 3/6 | 49/52 |

MTP uses the GGUF's multi-token prediction head. The number is the maximum draft length. The original 11-block mapping with MTP ran out of GPU memory [during initialization](20261229T004124Z-mtp/server.log). Moving block 40's expert weights to CPU made drafting feasible while retaining blocks 24–34 on CPU and the full context setting.

## Where the faster configuration failed

The [three-token trial](20261229T004505Z-three/results.json) averaged 50.8% higher decode throughput than Turing. It generated 1,083 tokens versus 1,109. Its 26.6% shorter elapsed time includes different output lengths. The exact scheduling response provides a more controlled comparison at 65.44 versus 42.84 tokens/s. The two different responses were unpack and retryIds. Every MTP configuration generated a decoder that prematurely multiplied single-digit counts by ten. For 1a2b it produced ten a characters and twenty b characters instead of abb. The three failed inputs share this defect. [Generated response](20261229T004505Z-three/unpack.json) · [Test failures](20261229T004505Z-three/grades.json)

The [test harness](grade.py) evaluated 11 distinct task and answer pairs in network-disabled, read-only Node containers. It reused results only for identical answers to identical tasks. The 52 examples measure a narrow coding regression suite. Single launches and a changing desktop load limit causal claims. Neither the CPU patch nor speculative verification has been established as the numerical root cause. No result here demonstrates general model quality.

## Engineering outcome

- The [new CPU implementation](../../../work/engine/fast.patch) preserved exact results on the [isolated operator replay](kernel.json). The full build changed one answer and had no end-to-end speed advantage.
- The [profile](20261229T003529Z-profile/splits.json) showed substantial time waiting on dependencies. See the [instrumentation patch](../../../work/engine/profile.patch) and journal for timing boundaries.
- The [Lab launcher](../Start-Qwen4-Lab.cmd) uses the rebuilt server with release CPU and CUDA math plugins. A [separate launcher smoke test](smoke-20261229T004719Z/response.json) reproduced the reference unpack response. It is available for development. The existing Turing launcher remains faster among the exact matches.

**Next milestone.** Replay the identical token prefix around the first divergent unpack token with drafting off and on. Compare the target model's top logits under single-token and batched verification, holding placement fixed. Locate the divergence before further speed tuning.
