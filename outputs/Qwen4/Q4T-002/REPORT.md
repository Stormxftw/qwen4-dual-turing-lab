# Q4T-002 | Does the dual-Turing speedup survive a change of coding task?

**28 December 2026 · Exploratory paired validation · Qwen4-35B-A3B UD-Q3_K_XL**

The tuned configuration cleared the speed and physical memory thresholds in both matched comparisons. It passed every functional example. **It failed the full-output equivalence requirement.** The scheduling answer used in Q4T-001 still matched on all four launches. Relying on that single example would have missed the divergence.

[Prospective protocol](protocol.md) · [Frozen inputs](run-20261228T173803Z/design.json) · [Methods and reproduction](README.md) · [Journal](journal.md) · [Timing data](run-20261228T173803Z/requests.csv) · [Pair comparisons](run-20261228T173803Z/pairs.csv)

![Task-level decode and host RAM trajectories](run-20261228T173803Z/figure.png)

## Results in acquisition order

| Launch | Mean tokens/s | HTTP s/task | Median resident GiB | Min available GiB | Median private GiB | Pages in/s |
|---|---:|---:|---:|---:|---:|---:|
| Stock A1 | 36.70 | 4.85 | 18.15 | 0.35 | 15.27 | 4873 |
| Tuned E1 | 42.78 | 3.96 | 4.99 | 13.12 | 15.75 | 1234 |
| Tuned E2 | 43.36 | 3.92 | 4.89 | 13.23 | 15.75 | 305 |
| Stock A2 | 38.70 | 4.44 | 18.28 | 0.42 | 15.33 | 837 |

Across the two launches per condition, mean decode rose from 37.70 to 43.07 tokens/s (+14.2%). All ten tuned measurements exceeded 40, and all ten stock measurements fell below it. Mean HTTP time fell from 4.65 to 3.94 seconds (15.3%). Stock generated 1430 tokens versus 1394 tuned. Different response lengths and content contribute to elapsed time. [Launch summaries](run-20261228T173803Z/launches.csv)

Physical memory availability rose substantially while private commit increased by about 0.45 GiB. Available memory declined during the timed portion of both E runs. A longer session might reclaim less. Page inputs are system-wide samples and cannot identify the source of any slowdown.

## Correctness and repeatability

| Task | A tokens/s | E tokens/s | A cases | E cases |
|---|---:|---:|---:|---:|
| Binary search | 38.83 | 42.98 | 8/8 | 8/8 |
| String decoder | 35.12 | 43.56 | 9/12 | 12/12 |
| Retry state and ordering | 38.58 | 43.72 | 8/8 | 8/8 |
| Matrix rotation | 38.25 | 42.70 | 8/8 | 8/8 |
| Minimum coin count | 37.74 | 42.40 | 8/8 | 8/8 |

Rates average both repetitions. Counts cover the 44 distinct examples once per configuration. All 20 timed responses stopped normally with zero prompt tokens cached. Each configuration reproduced its own five answers verbatim in reversed order. Across configurations, 0/5 raw answers matched in each pair. Only binary search matched after fence removal. Identical sources shared a test result. [Grading records and JS](run-20261228T173803Z/checks/) · [Reference controls](run-20261228T173803Z/controls.json)

For input `1a2b`, the [stock decoder](run-20261228T173803Z/A1/unpack.json) initialized the repeat count at ten times the first digit and produced ten a characters and twenty b characters. The [tuned decoder](run-20261228T173803Z/E1/unpack.json) multiplied only when a second digit was present and returned `abb`. The other stock failures were `99a1z` and `2a1a`. The three misses share a single underlying defect. Independent reference implementations passed all examples and a faulty decoder was rejected.

## Limits and decision

This is a comparison of two configurations on one Windows PC, with two launches per condition. The tasks were authored for the lab. There is no evidence about prior training exposure. Stock auto-fit and the fixed 15/27 split with CPU experts in blocks 24–34 differ in placement. E also releases the child working set once after readiness. Evaluating multiple changes together cannot establish which caused the gain. Numerical differences between execution paths could change greedy token selection. No logits or kernel traces were collected to test that hypothesis.

Leave both launchers unchanged. E is promising for these tasks. The result supports neither universal quality improvement nor output equivalence. Next, isolate placement with a fixed expert count and identical memory policy, comparing early and late blocks on the same prompts. Include a fixed-token workload to separate execution speed from generated content.
