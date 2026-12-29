# Q4T-001 | Expert placement and resident memory on dual Turing GPUs

**Technical report • 28 December 2026 • Exploratory single-host experiment**

## Finding

Selecting eleven late expert blocks for CPU execution raised warm decode throughput above 40 tokens/s on two launches. Releasing the server working set once after load reclaimed substantial physical memory, but one combined trial fell below the speed threshold. **The combined repeatability criterion remains unmet.** The experimental launcher uses condition E because it left more host memory available than D while retaining more display GPU headroom than F.

[Protocol](protocol.md) · [Decision log](journal.md) · [Materials, methods and commands](methods.md) · [Launch-level measurements](results.csv) · [Baseline](../README.md)

![Warm request rates, means and minimum sampled available host memory in chronological order](figure.png)

## Main comparison

| Condition | Launch means, tokens/s | Overall mean | Warm HTTP time | Resident set | Available RAM |
|---|---|---:|---:|---:|---:|
| Stock A | 36.39, 37.92, 37.93 | 37.41 | 12.24 s | 17.73 GiB | 0.67 GiB |
| Placement D | 42.47, 41.38 | 41.93 | 11.02 s | 17.75 GiB | 0.64 GiB |
| [Launcher E](RUN.md) | 42.95, 39.49 | 41.22 | 11.17 s | 4.28 GiB | 13.79 GiB |

Values average launch-level summaries. Resident set uses warm medians and available RAM uses warm minima. D was 12.1% faster than A on decode. E was 10.2% faster than A and reduced mean warm request time by 8.8%. E increased private commit from 15.01 to 15.42 GiB. The observed memory benefit applies to physical residency.

## Experimental contrasts

- **A — control.** Existing automatic placement with 640 and 512 MiB target margins. The comparison uses all fresh A launches. The historical result was used only to define the answer and motivate the target.
- **B — early experts.** The first twelve CPU expert blocks with a 26/16 split reduced throughput to 28.12 tokens/s. More GPU weight residency alone was a poor predictor of performance.
- **C — tighter margins.** Reducing the targets to 400 and 200 MiB reached 37.06 tokens/s, within the range of control launches.
- **D — late experts.** A 15/27 split with CPU expert tensors in blocks 24 through 34 reached 42.47 and 41.38 tokens/s. The 2070 SUPER held 6209 MiB of model buffers and the 2080 held 6931 MiB. The remaining expert buffers on CPU totaled 4576 MiB. The separate 10986 MiB embedding table used lazy reads. The server still reported all layers offloaded. That count alone does not describe tensor residency.
- **E — D plus a one-time working-set release.** Warm rates were 42.95 and 39.49 tokens/s. The median resident set fell from about 17.75 GiB in D to 4.28 GiB. Private commit remained about 15.42 GiB. The first requests took 12.83 and 12.78 seconds, compared with 13.45 and 13.06 in D. These observations cannot rule out extra faults on other workloads.
- **F — ten late blocks plus release.** A 16/26 split and CPU experts in blocks 24 through 33 moved approximately 416 MiB of weights to GPU. This left less room for the desktop. The first launch averaged 39.56 tokens/s, already below the acceptance threshold.

## Interpretation

The [expert descriptors](experts.txt) show a change in gate and up weight type at block 24. This suggests testing format-aware placement. B and D also differ in expert count, device boundary and layer position, so the results cannot attribute the speedup to a specific quantization kernel. No custom CUDA kernels were used.

System-wide pages input averaged 44/s in E1 and 5601/s in E2. One E2 sample exceeded 103000/s. This is insufficient to assign the slowdown to the process or to pagefile activity. The launch order was adaptive. Background activity, temperatures, file-cache state and GPU clocks varied. There was no randomization or independent machine replication.

## Independent launcher exercise

The [eight-request check](launcher-20261228T172416Z/check.json) used the actual [experimental launcher](../Start-Qwen4-Turing.cmd) with standard logging. Requests 2–8 averaged 43.00 tokens/s. The lowest available RAM measured at request completion was 13.70 GiB. All eight responses matched the historical text with zero cached prompt tokens. This short exercise cannot predict memory growth on diverse inputs. It is excluded from the benchmark comparison.

## Scope of the claim

The task is one short, deterministic JavaScript completion. Repeated identical answers verify this path only. They do not establish accuracy on other prompts, identical logits, large-context stability or a general quality guarantee. Aggregate throughput, thinking mode, speculative decoding, and changes to the model were not evaluated.

## Closeout

F2 measured 41.34 tokens/s. F1 and F2 together averaged 40.45. Neither E nor F passed the two-launch speed requirement. D passed speed alone. The next experiment should use a fixed, balanced A/E order across multiple previously unseen prompts to estimate launch variance, sustained residency and task-specific correctness.

The offline audit reconstructed all 11 launches. Each of the 33 benchmark responses contained 412 generated tokens with zero cached prompt tokens. All matched the reference assistant content and passed the same eight checks. The additional eight launcher requests matched as well. These are repeats of one example. See [measurements](results.csv), [audit code](../audit.py), [figure source](../figure.py) and [file checksums](SHA256SUMS.txt).
