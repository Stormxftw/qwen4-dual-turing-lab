# Q4T-006 | Does the CPU advantage survive a same-weight comparison?

28 December 2026 UTC · Qwen4-35B-A3B · Single-host, paired CPU operator experiment · Complete

**Yes, on the sampled projections.** With the same BF16 source, IQ4_XS reduced latency by 40.21% at six threads with rotating routes. It used 23.64% more packed space and produced lower relative error on each of the four tensors. This supports using measured CPU cost alongside byte size when choosing where to place experts. It leaves the effect on complete generation unresolved.

## Primary measurement

Each call computes one gate or up projection across eight experts. Values are medians of 16 batch means in microseconds. The combined row averages the two medians for each format before taking the ratio. Wins count lower per-tensor medians across four rounds.

| Six threads, rotating | IQ3_S µs | IQ4_XS µs | IQ3_S / IQ4_XS | Reduction | IQ4_XS wins |
|---|---:|---:|---:|---:|---:|
| Ascending sweep | 406.728 | 218.303 | 1.863 | 46.33% | 4/4 |
| Descending sweep | 283.969 | 194.675 | 1.459 | 31.45% | 4/4 |
| Combined | 345.348 | 206.489 | 1.672 | 40.21% | 8/8 observations |

Both launches passed the [prospective rule](protocol.md) of a lower median and at least three wins. Reusing the same eight experts yielded 357.747 versus 159.005 µs (2.250×). IQ4_XS won all 80 paired observations across threads, regimes and processes. These are repeated measures on four tensors. The two launches diverged sharply, especially at four threads. We retained all timings, including the first launch's 1,515 µs rotating IQ3_S median at four threads. System load, frequency and scheduling were uncontrolled. With two processes we make no population confidence claim.

![CPU latencies with both process medians](run-20261228T222052Z/figure.png)

## Fidelity to BF16

Entries are relative norm errors in percent, IQ3_S / IQ4_XS. Weight error compares reconstructed and original weights. Projection error uses the unrounded input with both matrices and float64 accumulation. Runtime error compares six-thread GGML output, including activation quantization, with the original BF16 matrix applied to the same float32 input using float64 accumulation. For each endpoint compute 100 × sqrt(Σ squared differences / Σ squared reference values). Pool sums before division.

| Block and projection | Weight | Projection | Runtime |
|---|---:|---:|---:|
| 23 gate | 14.0034 / 7.7683 | 13.9501 / 7.7267 | 13.9669 / 7.7561 |
| 23 up | 13.9473 / 7.7339 | 13.8851 / 7.6939 | 13.9038 / 7.7238 |
| 24 gate | 13.9107 / 7.7130 | 14.0363 / 7.7603 | 14.0567 / 7.7928 |
| 24 up | 13.8794 / 7.6898 | 13.9825 / 7.7241 | 14.0035 / 7.7585 |
| Pooled | 13.9360 / 7.7267 | 13.9606 / 7.7250 | 13.9798 / 7.7565 |

Both prespecified fidelity criteria passed on all four tensors. Each format covers 1,073,741,824 weights. Each tensor occupies 110 or 136 MiB respectively, a four-tensor increase of 104 MiB. The weight totals include all 256 experts per projection. The output test uses only one synthetic input vector.

## Methods and evidence

[Q4T-005](../Q4T-005/REPORT.md) compared different weights from the released GGUF. Here each projection from the [official BF16 shard](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/model-00023-of-00033.safetensors) was encoded twice from the same float32 expansion. We followed the [gate then up convention](https://github.com/huggingface/transformers/blob/main/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L628) for the fused rows. Both stock GGML encoders received all-ones importance weights. This comparison does not reproduce Unsloth calibration. It measures the combination of format and stock CPU implementation. It cannot identify a particular instruction or cache effect.

On the i7-9700K, each CPU graph used a 2,048-element vector and eight 512-element outputs. Seed 405 fixes the input and permutation. Rotating uses 32 disjoint groups. Repeated uses the first group. Sweeps reversed thread order and alternated format order. Timing covered the synchronous graph call after the route copy. Each batch followed 32 preparation calls. The [audit](audit.py) checked all 20,480 timed records against the schedule. Another 20,480 calls prepared the batches.

**Implementation check.** All 2,560 route validations passed against dequantized weights and reference Q8_K activations. Maximum relative L2 was 8.411 × 10⁻⁸ and maximum absolute discrepancy was 7.523 × 10⁻⁷. Each of 256 tensor-route combinations had one output hash across both processes and five thread counts within its format. The audit verified the source and packed hashes, all 1,024 expanded weight hashes and all BF16 products via a second summation path. Reconstruction sums use the encoder's decoded weights. No independent second decoder was used.

**Next milestone.** Replay recorded hidden states and expert IDs from the same fixed token sequence on both encodings. Check whether the latency and error direction survives real routing and activation distributions. No training, kernel edits, model replacement or launcher changes were made.

[Reproduction and journal](README.md) · [Timing summary](run-20261228T222052Z/summary.csv) · [Pairs](run-20261228T222052Z/paired.csv) · [Error sums](run-20261228T222052Z/accuracy.csv) · [Audit output](run-20261228T222052Z/offline.txt)
