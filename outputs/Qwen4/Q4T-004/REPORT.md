# Q4T-004 | CPU expert placement within and across weight formats

28 December 2026 · Qwen4-35B-A3B UD-Q3_K_XL · Exploratory single-machine experiment

[Protocol](protocol.md) · [Decision log](journal.md) · [Methods and commands](README.md) · [Raw measurements](run-20261228T180359Z/) · [Offline audit](audit.py)

## Result

**The largest gain occurred at the format boundary in both traversals.** Moving four CPU expert blocks from 20–23 to 24–27 raised mean decode from 31.00 to 33.26 tokens/s (+7.28% using unrounded group means). The effect exceeded the largest absolute within-format change by 3.25 percentage points forward and 5.46 in reverse. This meets the prespecified directional criterion. It supports considering weight format when testing placements on this host. The mechanism remains unresolved.

![Measured rates for both traversals](run-20261228T180359Z/figure.png)

| Shift | Forward | Reverse | Gate and up formats |
|---|---:|---:|---|
| A to B | +3.42% | +2.45% | IQ3_S throughout |
| B to C | +6.67% | +7.91% | IQ3_S to IQ4_XS |
| C to D | −0.90% | −0.47% | IQ4_XS throughout |

[Unrounded contrasts](run-20261228T180359Z/contrasts.csv) · [All launch measurements](run-20261228T180359Z/launches.csv)

| Group | Forward tokens/s | Reverse tokens/s | Mean | Median 2070 SUPER MHz, forward / reverse | Median 2080 MHz, forward / reverse |
|---|---:|---:|---:|---:|---:|
| A | 30.35 | 29.89 | 30.12 | 1275 / 1275 | 1237.5 / 1215 |
| B | 31.39 | 30.62 | 31.00 | 1305 / 1282.5 | 1282.5 / 1245 |
| C | 33.48 | 33.04 | 33.26 | 1395 / 1410 | 1380 / 1485 |
| D | 33.18 | 32.89 | 33.03 | 1395 / 1380 | 1425 / 1455 |

C was fastest in both orders. Shifting four layers farther to D slightly reduced speed. Both GPUs also clocked higher in C than in B in both orders. These observations are consistent with a difference in execution cost or utilization. The present experiment cannot tell whether boost behavior explains the placement effect.

Eight launches yielded sixteen exact 192-token continuations, with zero cached prompt tokens. All eight excluded warm-ups matched the historical answer. Across fixed requests, the lowest available host RAM sample was 13.84 GiB. The highest launch mean for system pages input was 494/s in A1, compared with 10/s in A2. These system-wide observations were retained without exclusion.

**Next experiment.** Compare CPU execution of IQ3_S and IQ4_XS expert projections in isolation using the same dimensions, input activations, routing indices, thread count and warmed buffers. This removes GPU boost and transformer depth from that timing comparison.

## Experimental control

The earlier [Q4T-003 study](../Q4T-003/REPORT.md) found a 13.9% speed difference when exchanging nine CPU expert blocks. This study moves four blocks at a time. Two shifts keep gate and up projections in the same format. One crosses the format boundary. These experiments test different exchanges and should not be pooled.

| Group | Movable blocks | Gate and up | CPU experts, MiB | 2070 SUPER model, MiB | 2080 model, MiB |
|---|---|---|---:|---:|---:|
| A | 16–19 | IQ3_S | 4784 | 6209.02 | 6723.31 |
| B | 20–23 | IQ3_S | 4784 | 6209.02 | 6723.31 |
| C | 24–27 | IQ4_XS | 4992 | 6209.02 | 6515.31 |
| D | 28–31 | IQ4_XS | 4992 | 6209.02 | 6515.31 |

Each row includes an additional eight fixed CPU blocks, 32–39. Only the routed expert weights move. Down projections remain Q4_K. Every movable group includes one full-attention layer. The split between devices is unchanged. The audit checks all 36 host tensor overrides, layer boundary, file digests, token IDs, cache counters and server timing calculations.

## Interpretation limits

The cross-format shift moves 208 MiB of model weight from the RTX 2080 to the CPU. A faster result with more host weight would be inconsistent with a simple rule of minimizing CPU bytes for this workload. It would not distinguish format-specific kernel costs from routing, synchronization, layer identity, driver behavior or GPU clock changes. Group D also joins the fixed CPU region. The forward and reverse order balances linear drift, but both D launches ran near the center of the study.

These are two traversals of one forced sequence on a shared desktop. The analysis is descriptive. It cannot establish general model quality or natural chat throughput. No launch settings were promoted. The previous 11-block launcher remains unchanged.

