# Q4T-001 · Materials and methods

28 December 2026 • Single-host exploratory inference study • Clock in UTC

## Question

Can stock llama.cpp exceed 40 generated tokens per second on two 8 GiB Turing cards while preserving a fixed answer and leaving more physical memory available? The experimental unit is one new server process. Each process performs one initial request and two warm repeats. The earlier [36.50 tokens/s run](../../evidence/20261228T170025.244789Z/runs.json) supplied the reference response. New auto-fit controls supply the denominator.

## Materials

- Windows 11 Home, i7-9700K, 31.92 GiB visible RAM, NVIDIA 621.01. PCI device 01 is the RTX 2070 SUPER and 03 the RTX 2080. PCI ordering is explicit. Each has 8192 MiB. G drive uses NTFS. No clock lock, desktop isolation, service shutdown or driver changes.
- [Pinned Qwen4-35B-A3B Unsloth Dynamic 3.5 UD-Q3_K_XL](../../../work/qwen-assets.json). The original download log records SHA-256 verification of both files. The harness rechecks file lengths and uses the same paths. [Runtime archive digests and grading image](../../evidence/provenance/assets.json). llama.cpp b13743, CUDA 12.4 release, Python 3.12.5, Docker Node 24. No runtime or model patches.
- Single slot, 4096 context, Flash Attention, Q8_0 K and V, batches and microbatches of 128, six CPU threads, thinking disabled. No speculation. Seed 42, temperature zero, 768 output cap, no prompt reuse. Identical scheduling [request](../../evidence/20261228T170025.244789Z/request.json) and [eight assertions](../../Arete-Baseline.py). Every benchmark stores the complete response including Markdown. The grader strips a single enclosing code fence and runs the resulting function in a restricted, read-only, network-disabled Docker container.
- All throughput trials use log verbosity 5. The separate launcher checks use standard logging. The runtime can reuse its existing CUDA cache and Windows file cache. Initial request does not imply cold disk or cold CUDA cache.

## Outcomes and checks

The [protocol](protocol.md) precedes the control. [Decision log](journal.md) records the two prospective amendments. A condition passes speed if each of two new server launches averages strictly above 40 across requests two and three. Exactness compares the entire decoded assistant content with historical request one, including whitespace and fences. It excludes IDs, timestamps and timing metadata. Separate tests require normal completion and all eight cases. The launcher checks compare the same content without regrading duplicates.

The server reports decode throughput as (generated tokens minus one) divided by decode seconds. The first token belongs to prompt processing. Summaries average per-request rates, then weight each server launch equally. HTTP seconds are measured by the client and include prefill. No observations are discarded for performance. Absolute numbers are descriptive. Two launches are insufficient to estimate a reliable tail latency or confidence interval.

The Windows sampler reads GlobalMemoryStatusEx, GetProcessMemoryInfo and the PDH Memory Pages Input/sec counter, then nvidia-smi and sleeps 850 ms. Sample intervals include query overhead. Warm WS is median resident process working set. Free is the minimum sampled available host memory, including reclaimable pages. Private bytes measure committed private allocation, not residency. Pages input is the unweighted mean of system-wide samples, including file-backed reads. Interval boundaries can straddle phases. GPU peaks include desktop allocations. Launcher memory checks are endpoint snapshots, not continuous minima.

Only E and F ask Windows to release the child server working set once after health readiness. The intervention affects residency and can incur faults on later access. It neither reduces the file sizes nor guarantees a lower commit requirement. Startup still needs adequate memory before this step. No global cache flush, pagefile change, persistent memory cap or recurring trim is performed.

## Reproduction

Use the [existing lab setup](../README.md) and stop other servers using port 18988. Run from outputs/Qwen4 in PowerShell, with Docker Desktop running. Choose unused alphanumeric labels. Never run two trials concurrently.

~~~powershell
python -B experiment.py RepeatA
python -B experiment.py RepeatB --fit off -ngl 99 -ts 26,16 -ncmoe 12
python -B experiment.py RepeatC --fit on -fitt 400,200
python -B experiment.py RepeatD --fit off -ngl 99 -ts 15,27 -ot '^blk\.(2[4-9]|3[0-4])\.ffn_.*_exps\.weight=CPU'
python -B experiment.py RepeatE --fit off -ngl 99 -ts 15,27 -ot '^blk\.(2[4-9]|3[0-4])\.ffn_.*_exps\.weight=CPU' --trim-once
python -B experiment.py RepeatF --fit off -ngl 99 -ts 16,26 -ot '^blk\.(2[4-9]|3[0-3])\.ffn_.*_exps\.weight=CPU' --trim-once
python -B audit.py
python -B check_launcher.py
~~~

Each trial directory contains plan.json, summary.json and timestamped raw evidence including launch arguments, telemetry, responses, generated code, server logs and grading. Earlier plans without trim_once mean false. The [offline audit](../audit.py) reconstructs results.csv and checks request consistency, flags, cache use, grading records and stored summaries. The [tensor probe](tensors.py) scans the header for rank-three expert descriptors. Run it from outputs/Qwen4 with that directory on PYTHONPATH. It is a targeted diagnostic, not a general GGUF parser.
