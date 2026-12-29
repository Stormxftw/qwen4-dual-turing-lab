# Q4T-002 | Reproduction guide

Study record for 28 December 2026 UTC. See [protocol](protocol.md), [decision log](journal.md), [fixed examples](cases.py) and [archived design](run-20261228T173803Z/design.json). The study uses the existing [machine and assets](../study/methods.md). No publication or upload is part of the experiment.

## Reproduce from outputs/Qwen4/Q4T-002 on this PC

Stop servers on port 18988. Use Python 3.12 and Docker Desktop with the cached node:24-bookworm-slim image, both GGUF shards and the pinned Windows build from Q4T-001. The driver checks lengths and records the model manifest hash. It relies on the prior full weight verification. The figure requires matplotlib. Use a separate directory for each new run, created automatically.

~~~powershell
python -B run.py
$run = (Get-ChildItem -Directory -Filter 'run-*' | Sort-Object Name | Select-Object -Last 1).Name
python -B controls.py $run
python -B audit.py $run --grade
python -B audit.py $run
python -B figure.py $run
~~~

For the archived offline audit use the following from the same directory. It regenerates the two CSVs and checks saved test artifacts, unchanged local inputs and timing formulas. It never executes generated JS in offline mode.

~~~powershell
python -B audit.py run-20261228T173803Z
~~~

## Measurement details

The launch unit is a fresh process. The stock configuration is automatic fit with 640/512 MiB margins. The tuned configuration uses a fixed 15/27 split, blocks 24 through 34 expert weights on CPU, and one Windows EmptyWorkingSet call after readiness. Both use the original UD-Q3_K_XL files, llama.cpp b13743, PCI ordering (2070 SUPER, 2080), one slot, 4096 context, q8_0 caches, Flash Attention, six CPU threads, batch and microbatch 128, temperature zero, seed 42, thinking off, 768 output cap, verbosity 5. Each launch first answers the old scheduling prompt. These four warm-ups are excluded and preserved. Disk and CUDA caches are not flushed.

For each task, compute 1000 times (generated tokens minus one) divided by decode milliseconds. Arithmetic means weight each task equally. HTTP time includes prefill, differing output lengths and local client overhead. The primary comparison uses five tasks per launch and two launches per configuration. Individual requests are repeated measures. No significance claims.

The existing sampler polls Windows physical memory, server working set, committed private bytes, system-wide pages input per second and nvidia-smi. A sample is assigned to the phase when collection begins. Only task samples count. The two memory metrics are the median resident set and minimum sampled available RAM per launch. Neither is a bound on startup requirements. The working-set intervention can move faults to later requests. The pages counter includes other processes and mapped files.

Full output equality includes fences and whitespace. For grading only, strip surrounding whitespace and one optional JS fence. Each distinct task/source pair runs once using the Q4T-001 Docker sandbox. Repeated identical sources share the verdict. The suite verifies examples with frozen inputs. It does not prove asymptotic behavior or general correctness. Test-case totals describe coverage rather than independent trials.
