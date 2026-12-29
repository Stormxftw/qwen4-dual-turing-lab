# Q4T-004 | Methods and reproduction

28 December 2026 UTC. The lab record consists of the [protocol](protocol.md), [journal](journal.md), [technical report](REPORT.md) and [timestamped evidence](run-20261228T180359Z/). Study files are local. No launcher settings were changed.

## Environment

Use the [existing Qwen4 lab setup](../study/methods.md). The host runs Windows 11 on an Intel Core i7-9700K with 32 GB installed RAM, RTX 2070 SUPER first in PCI order and RTX 2080 second, each with 8 GiB. The [design manifest](run-20261228T180359Z/design.json) contains the observed driver and Python versions, server hash and dependency hashes. Unsloth Dynamic 3.5 UD-Q3_K_XL is pinned in the [asset manifest](../../../work/qwen-assets.json). The original download was checked against both SHA-256 digests. This experiment rechecks lengths, hashes the manifest and uses the same files.

Each process uses llama.cpp b13743, the 15/27 split in layer mode, auto-fit off, one 4096-token context, Flash Attention, q8_0 K/V, six CPU threads, batch and microbatch 128, thinking off, verbosity 5. Each uses the identical CUDA cache path and one post-load Windows working-set release. No clock locks, OS cache clearing or system-wide memory changes. The desktop remains active.

## Reproduce

Use PowerShell from outputs/Qwen4/Q4T-004 with Python 3.12. Stop competing inference servers on port 18988. Keep the lab folder hierarchy. Use default Python assertion settings. The driver creates a fresh UTC directory. No generated code executes in this study. Docker is unnecessary. Plotting needs matplotlib.

~~~powershell
python -B crossover.py
$run = (Get-ChildItem -Directory -Filter 'run-*' | Sort-Object Name | Select-Object -Last 1).Name
python -B audit.py $run
python -B figure.py $run
~~~

For offline reconstruction of the existing evidence, use the following command. It requires the original lab dependencies and runtime on disk and writes launches.csv and contrasts.csv. It does not load the model.

~~~powershell
python -B audit.py run-20261228T180359Z
~~~

## How the comparison works

Groups A through D specify which additional four blocks keep their gate, up and down routed expert tensors on CPU. Blocks 32 through 39 always do. Other components follow the same layer split. A and B exchange only IQ3_S gate/up tensors. C and D exchange only IQ4_XS gate/up tensors. All down projections use Q4_K. The boundary between B and C changes the bytes of each gate and up tensor from 110 to 136 MiB, adding 208 MiB across eight tensors. The logs report allocation sizes at limited precision.

After one excluded scheduling warm-up, two requests per process use the [Q4T-003 forced continuation](../Q4T-003/README.md). They share the same 13-token prompt, 192 target IDs, grammar, greedy sampler and seed 42. The grammar forces one token ID per step. There are 191 decode intervals, since the first token belongs to prefill. The audit divides 191000 by server decode milliseconds and checks the reported rate. Grammar work is included. Compare these measurements only with similar fixed workloads. Warm-up text is secondary, with no functional or general model-quality evaluation.

A launch mean is the arithmetic mean of its two requests. Both traversals use spatial order for comparisons. For instance, in reverse order the B-to-C change is still 100 times (C2/B2 minus 1). The decision uses unrounded launch means. The margin in percentage points subtracts the larger absolute within-format change from the signed B-to-C gain. Both margins must be positive. The three contrasts share observations and are correlated.

The original sampler records Windows process and host counters plus nvidia-smi roughly once a second. Summaries include only samples beginning in the two fixed requests. WS and private commit are process medians in GiB. Available physical RAM is a system-wide sampled minimum. Pages input per second is a system-wide mean including file-backed activity. GPU clocks, utilization and temperature are medians. No sampling result is a hardware limit or a causal attribution.
