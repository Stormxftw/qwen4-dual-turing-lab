# Q4T-005 | Reproduce the isolated CPU experiment

See [results](REPORT.md), [protocol](protocol.md), [journal](journal.md), [bindings](backend.py) and [benchmark driver](bench.py). The archived run is run-20261228T182036Z. The raw logs for [ascending](run-20261228T182036Z/1/times.csv) and [descending](run-20261228T182036Z/2/times.csv) sweeps contain elapsed nanoseconds for every timed graph call. Validation rows are recorded separately for [process 1](run-20261228T182036Z/1/validation.csv) and [process 2](run-20261228T182036Z/2/validation.csv).

## Environment

Windows 11 x64, Core i7-9700K, eight logical processors, 12 MiB L3, Python 3.12.5 x64, NumPy 2.2.3, matplotlib 3.10.3 for figures. Use the original [lab runtime](../../evidence/provenance/assets.json) and [GGUF model](../../../work/qwen-assets.json) in the existing folder layout. The [design record](run-20261228T182036Z/design.json) pins the DLLs and scripts. The four local ABI headers in abi/ were retrieved from the matching [llama.cpp revision](https://github.com/ggml-org/llama.cpp/tree/7635c1fd4/ggml/include). The Python ctypes signatures and struct layouts are specific to this version and host. Do not substitute different DLLs without rechecking the ABI. No compilation or model server required.

## Run

From outputs/Qwen4/Q4T-005 in PowerShell use default Python assertion settings. Keep other CPU workloads stable. The driver starts two fresh child processes and creates one new UTC directory. Backend discovery runs separately before the timed children. It may list NVIDIA devices. All timed graph calls are on the explicitly selected CPU backend.

~~~powershell
python -B bench.py
$run = (Get-ChildItem -Directory -Filter 'run-*' | Sort-Object Name | Select-Object -Last 1).Name
python -B audit.py $run
python -B figure.py $run
~~~

To reanalyze the archived run without executing native model code, run the following. The audit checks local file hashes, input generation, matching tensor hashes across processes, all call indices, order, timing counts, recorded error limits and output hash consistency. It reconstructs summary.csv and paired.csv. It relies on the saved numerical error measurements. A fresh benchmark is needed to recompute the float64 references.

~~~powershell
python -B audit.py run-20261228T182036Z
~~~

## Timing and reference

One synchronous ggml_backend_graph_compute call evaluates a single ggml_mul_mat_id node with shapes [2048,512,256], [2048,1,1] and [8,1]. Wall time uses perf_counter_ns around the ctypes call, including dispatch and worker overhead. CPU thread counts are requested through ggml_backend_cpu_set_n_threads. No CPU affinity or frequency lock. Packed tensors are copied directly from the GGUF offsets into GGML CPU buffers once. Data shapes, file offsets, hashes and expert IDs are stored in each inputs.json. The rotating order is a seeded permutation in 32 groups of eight. It cycles through all 256 experts in every batch. Reuse always uses group zero. There is no cache flush. Four rounds rotate pair order and alternate format order; each batch has 32 untimed preparation calls followed by 32 timed calls. Process 2 reverses thread order and initial format order.

The reference uses ggml-base dequantization for each selected matrix. NumPy einsum with float64 accumulation computes two products, one with the original float32 input and one with its Q8_K reference round trip. Error is the norm of the output difference divided by the reference norm per group of 4096 values. A separate maximum element error checks outliers. Validation runs before the timed batches at every thread setting. The synthetic vector and expert IDs are held constant for input matching. Different blocks have different packed weights, so cross-format output equality is not expected.
