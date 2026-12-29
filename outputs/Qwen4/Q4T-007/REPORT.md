# Q4T-007 | CPU replay with recorded Qwen4 activations and routes

28 December 2026 UTC · Single-host paired experiment · [Prospective protocol](protocol.md) · [Laboratory journal](journal.md) · [Reproduction](README.md)

**The Q4T-006 direction persisted.** For one forced JavaScript continuation, the larger IQ4_XS representation took 51.97% less CPU time per routed projection than IQ3_S. Both launches met the speed criterion and all four tensors met the fidelity criterion. This extends the synthetic-input result to observed hidden states and routing decisions on this trace.

![Latency and projection error](run-20261228T222949Z/figure.png)

## Endpoint 1 — six-thread latency

| Process | IQ3_S µs | IQ4_XS µs | Ratio | Reduction | Pairs favoring IQ4_XS |
|---|---:|---:|---:|---:|---:|
| 1 | 281.030 | 135.326 | 2.077× | 51.85% | 4/4 |
| 2 | 272.415 | 130.482 | 2.088× | 52.10% | 4/4 |
| Mean of process medians | 276.723 | 132.904 | 2.082× | 51.97% | 8/8 observations |

Each call covers a single gate or up projection for eight ordered experts. One measured trace mean equals the sum of 192 graph durations in ns divided by 192,000 to obtain µs. For each format take the median of 16 means per process (four tensors × four rounds). The speed ratio divides mean IQ3_S latency by mean IQ4_XS latency. Reduction equals 100 × (1 − IQ4_XS latency / IQ3_S latency). Pair wins compare the four-round medians within each tensor. Both launches exceeded the required three wins and lower overall median. See [paired measurements](run-20261228T222949Z/paired.csv) and [summary](run-20261228T222949Z/summary.csv).

Each timed trace immediately followed an untimed pass on the same tensor. The schedule rotates pairs and alternates format order. We retained all 12,288 timings, including individual calls as long as 6,033.6 and 1,925.7 µs in the respective launches. Another 12,288 calls warmed the traces. The clock covers synchronous GGML graph computation after copying activations and IDs. The host was a Windows desktop without frequency, affinity or background-load controls. Two launches replay the same observations. These data cannot estimate variation across prompts or machines.

## Endpoint 2 — projection fidelity

| Block | Projection | IQ3_S relative L2 | IQ4_XS relative L2 |
|---|---|---:|---:|
| 23 | gate | 10.6264% | 5.8599% |
| 23 | up | 12.0415% | 6.6786% |
| 24 | gate | 10.0538% | 5.5799% |
| 24 | up | 11.3380% | 6.2960% |
| Pooled | All four | 10.9642% | 6.0748% |

For every routed occurrence, the reference is the original BF16 expert matrix expanded exactly to float32 and multiplied by the recorded float32 vector with float64 accumulation. The comparison uses runtime outputs, including activation quantization. Compute 100 × sqrt(Σ(output − reference)² / Σreference²). Pool squared sums before division. Repeated experts count each time selected. All eight positions have equal treatment before router weighting. [Error sums](run-20261228T222949Z/accuracy.csv) use type 21 for IQ3_S and 23 for IQ4_XS. Each format contributes 3,145,728 output scalars. Both launches reproduced the same validation arrays.

## Trace and validity

We fed the [Q4T-003 target IDs](../Q4T-003/run-20261228T174808Z/target.json) after the 13-token scheduling prompt to Unsloth Qwen4-35B-A3B UD-Q3_K_XL. Each row records computation **on** that target input, including the final ID. This is teacher forcing. It does not reconstruct every internal server state from Q4T-003. For each block the GGML evaluation callback read the live MUL_MAT_ID sources and result. Gate and up had identical vectors and ordered expert IDs at every step within each block. Each route had eight distinct valid indices.

| Block | Distinct activations | Distinct ordered routes | Experts visited | Mean experts shared with previous step |
|---|---:|---:|---:|---:|
| 23 | 192 | 192 | 138/256 | 2.628/8 |
| 24 | 192 | 192 | 112/256 | 3.361/8 |

Overlap is the mean intersection size over 191 adjacent route pairs per block. [Route ledger](run-20261228T222949Z/routes.csv). All 768 native replay outputs matched capture byte for byte. The audit verified the recorded input hashes, packed and BF16 file hashes, timing sequence and launch agreement. A second computation checked 24 BF16 products with a different summation path and recomputed each timing median. [Audit](run-20261228T222949Z/offline.txt) · [Cross-check](run-20261228T222949Z/check.txt)

## Interpretation and boundaries

Q4T-006 found 1.67× on synthetic rotating routes and 2.25× on a repeated route. This trace yielded 2.08×. Partial expert reuse is one plausible contributor. The comparisons also differ in inputs, trace length, scheduling and host conditions, so they cannot isolate a cache effect.

The timing test used [Q4T-006 matched weights](../Q4T-006/REPORT.md) with uniform importance weights, 136 versus 110 MiB per tensor. The released GGUF supplied the trace and the native replay control. We held its routing fixed even when varying the encoding. The trial excludes down projections, router mixing, GPU transfer, remaining layers and feedback of altered activations into subsequent routing. These results measure CPU operator cost and deviation from a local matrix product. They establish neither a whole-model throughput gain nor task quality. Expert placement still has to account for GPU opportunity cost and memory limits.

**Next milestone — Q4T-008.** Test generalization with a fixed panel of held-out prompts from different domains, using freely generated continuations. Keep the same paired replay and report each prompt separately before pooling.
