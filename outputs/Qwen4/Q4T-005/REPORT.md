# Q4T-005 | Can the larger expert projection run faster on CPU?

28 December 2026 UTC · Intel Core i7-9700K · llama.cpp b13743 · Qwen4-35B-A3B UD-Q3_K_XL

**Yes, on the tested CPU and tensors.** At six threads with rotating experts, the installed CPU backend took 167.98 µs for IQ4_XS and 268.70 µs for IQ3_S per eight-expert projection. This corresponds to 37.5% lower latency, or 1.60 times the projection throughput. The IQ4_XS packed weight payload was 23.6% larger. The direction replicated in all four matched gate/up pairs in each process. This meets the [prespecified decision rule](protocol.md).

[Methods and commands](README.md) · [Decision log](journal.md) · [Design hashes](run-20261228T182036Z/design.json) · [Summary](run-20261228T182036Z/summary.csv) · [Tensor pairs](run-20261228T182036Z/paired.csv)

![Projection time and thread scaling](run-20261228T182036Z/figure.png)

## Primary endpoint

A call performs one gate OR one up projection for one synthetic token, eight routed experts, 2048 inputs and 512 outputs per expert. CPU graph scheduling and activation preparation are included. Weight I/O, graph construction, Python input updates and the validation calculation are excluded. There is no transformer loop or GPU work in this timing window.

| Process | IQ3_S µs | IQ4_XS µs | IQ4_XS throughput ratio | IQ3_S effective GB/s | IQ4_XS effective GB/s | Pairs favoring IQ4_XS |
|---|---:|---:|---:|---:|---:|---:|
| Ascending threads | 265.55 | 170.52 | 1.56× | 13.57 | 26.13 | 4/4 |
| Descending threads | 271.85 | 165.45 | 1.64× | 13.26 | 26.94 | 4/4 |

Effective throughput divides selected packed bytes by time. Each projection uses 3.4375 MiB for IQ3_S or 4.25 MiB for IQ4_XS. Cache hits, input and output movement, and internal memory traffic are not represented by that byte count. No hardware DRAM counters were measured.

## Secondary results

Each cell is the arithmetic mean of two process medians in microseconds. Each process median summarizes 16 batch means per condition, each batch containing 32 timed calls. All 20,480 timing observations were retained.

| CPU threads | Rotating IQ3_S | Rotating IQ4_XS | Reused IQ3_S | Reused IQ4_XS |
|---:|---:|---:|---:|---:|
| 1 | 1385.75 | 446.43 | 1350.75 | 376.86 |
| 2 | 703.54 | 247.98 | 680.13 | 192.73 |
| 4 | 367.55 | 170.88 | 352.49 | 102.27 |
| 6 | 268.70 | 167.98 | 255.04 | 87.93 |
| 8 | 309.17 | 195.06 | 288.71 | 105.18 |

At six threads reusing the same eight IDs, the throughput ratio rose to 2.90×. IQ4_XS was more sensitive to route reuse. This is compatible with cache effects, but the test did not count cache misses. The rotating IQ4_XS measurement changed little from four to six threads. Eight-thread results were variable, especially IQ3_S rotating (365.95 versus 252.39 µs). Do not infer a universal thread optimum from two launches.

## Numerical check

Across both processes, five thread counts, eight tensors and 32 disjoint routes, the audit checked 2560 output groups containing 10,485,760 scalar outputs. The 256 distinct tensor/route groups each produced one stable SHA-256 across threads and processes. Against float64 accumulation with dequantized weights and the reference Q8_K input, worst group relative L2 was 8.39 × 10⁻⁸ or lower, and worst absolute element error was below 7.44 × 10⁻⁷. Both passed the protocol. Median relative L2 against the unrounded input was 0.693% for IQ3_S and 0.698% for IQ4_XS. That comparison includes activation rounding. The reference shares GGML decoding routines and is independent only in accumulation and activation preparation. This is not a comparison to original full-precision model weights.

## Relationship to Q4T-004

In [Q4T-004](../Q4T-004/REPORT.md), B to C moved four blocks with two affected projections each. Mean per-token decode time across the four requests per configuration fell from 32.26 to 30.07 ms, a 2.19 ms gap. Multiplying eight operations by the observed rotating difference of 100.72 µs gives **0.81 ms**. Using the repeated-ID difference gives 1.34 ms. Both are scale checks assuming sequential calls, not attributable time savings or bounds. Real routing, GPU kernel changes, synchronization, potential fusion, clock changes and cache conditions can all affect the relationship.

The CPU result supports a plausible contributor to the placement gain. The real tensors differ in layer and values. Only two pairs of blocks, one synthetic activation, one host and one build were tested. The operator test does not establish which instruction sequence is responsible, the effect of changing format on the same source matrix, or an end-to-end speedup. No runtime or launcher changes follow from this experiment.

**Next experiment.** Quantize the same source matrices into both formats with a documented calibration policy, then repeat the matched CPU comparison and separately measure error against those source matrices. Preserve the original model and all launcher settings.
