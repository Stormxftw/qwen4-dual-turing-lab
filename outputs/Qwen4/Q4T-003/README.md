# Q4T-003 | Methods and reproduction

The [prospective protocol](protocol.md) defines the primary comparison. [Archived design](run-20261228T174808Z/design.json) records file hashes and hardware. Raw launch directories contain plan.json, placement.json, a complete llama.cpp log, timed requests and responses, and periodic telemetry. All journal times are UTC.

## Setup

Use the [Q4T-001 lab setup](../study/methods.md) with both pinned [GGUF shards](../../../work/qwen-assets.json) and Docker Desktop with the existing node:24-bookworm-slim image. The experiment checks model file lengths and hashes the manifest. It relies on the original download verification for the weights. The audit also checks the local executable and study dependencies. Windows, Python 3.12, llama.cpp b13743 CUDA 12.4, Core i7-9700K, RTX 2070 SUPER then RTX 2080 in PCI order, 32 GB installed RAM. No clock locking. Do not run another model on port 18988 while testing.

In PowerShell, from outputs/Qwen4/Q4T-003, start a new timestamped run. Keep the process in the foreground until all four launches have exited. Check progress for exceptions before grading. Use Python without optimization because validation uses assertions.

~~~powershell
python -B trial.py
$run = (Get-ChildItem -Directory -Filter 'run-*' | Sort-Object Name | Select-Object -Last 1).Name
python -B audit.py $run --grade
python -B audit.py $run
python -B figure.py $run
~~~

To reconstruct the archived measurements without launching the model or executing generated code, use the following command. This rewrites the four derived CSV files. Figure generation separately requires matplotlib.

~~~powershell
python -B audit.py run-20261228T174808Z
~~~

## Fixed workload

The driver uses a raw 13-token prompt for both placements. It retokenizes the archived [scheduling answer](../evidence/20261228T170025.244789Z/response-1.json) with special-token insertion disabled. The first 192 IDs become exact GBNF token terminals, one per step, on the native completion endpoint. It compares every returned ID to [target.json](run-20261228T174808Z/target.json). The target includes the original response formatting. The launch mean weights both requests equally. The first generated token is in prefill, leaving 191 decode intervals per request. The model still performs autoregressive computation while the grammar forces the continuation. Grammar overhead is included. This is neither a kernel microbenchmark nor a natural generation speed estimate.

## Free generation

Separate chat requests use the original Q4T-002 [prompts and JavaScript cases](../Q4T-002/cases.py) with top-five log probabilities enabled. Same 4096 context, one slot, Flash Attention, q8_0 KV, six CPU threads, 128 batch and microbatch, temperature zero, seed 42, no thinking, 768 token cap and no prompt reuse. A single historical scheduling warm-up per launch is excluded. These tasks were seen previously. They test repeatability and divergence, not generalization. Raw output comparison includes whitespace and Markdown. Only the isolated grader removes an optional fence. One result is retained per unique task/source pair. Controls for this fixed suite are in [Q4T-002](../Q4T-002/run-20261228T173803Z/controls.json).

The audit checks that the reported token bytes reconstruct the exact message. Steps are one-based and include the stop decision. A score difference means any change to the ordered pairs of ID and reported log probability. A rank difference means any change to the five IDs in order. A token difference means different selected IDs. Compare distributions only up to and including the first selected-token difference, while the histories still match. Margins are top-one minus runner-up reported log probabilities in natural log units. A blank field means no observed difference on that comparison. Exact top-five agreement gives no information about the remainder of the vocabulary.

## Telemetry

The original sampler reads GPU counters, Windows working set and private memory, available host RAM and system-wide page input near one-second intervals. The launch CSV reports fixed-request samples only, with median resident and private GiB, minimum available GiB, mean pages input per second and median SM clocks in MHz. The measurements can include other desktop activity. One Windows working-set release occurs after the server becomes ready in every launch. All commands and responses are saved before grading.
