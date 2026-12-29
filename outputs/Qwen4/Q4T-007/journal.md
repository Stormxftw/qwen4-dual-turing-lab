# Q4T-007 | Laboratory journal

28 December 2026 UTC. The [protocol](protocol.md) was written before collection. Local console times were UTC−5. The [design record](run-20261228T222949Z/design.json) pins the successful capture script, trace, benchmark, core DLLs and encoding manifest. No training, kernel modification, deployment or public posting.

## Instrumentation and deviations

The installed runtime had no local llama.h. A sandbox DNS lookup failed. The approved retrieval of the [matching upstream header](https://raw.githubusercontent.com/ggml-org/llama.cpp/7635c1fd4/include/llama.h) succeeded. The ctypes model, context and batch structs measured 80, 192 and 56 bytes. Supporting GGML declarations come from [Q4T-005](../Q4T-005/abi). A CIM memory query was unavailable in the sandbox and psutil was absent. Windows GlobalMemoryStatusEx reported approximately 16.38 GiB available before loading.

1. [Attempt 1](capture1.log) failed before model loading. The CPU buffer type symbol resides in ggml-base.dll. Replacing the CPU DLL lookup fixed the binding.
2. [Attempt 2](capture2.log) loaded weights and logged the prompt but gave no step confirmation for over two minutes. The runtime listed RTX 2080 first and RTX 2070 SUPER second. The second card had little free VRAM. I verified the command line and log before stopping this capture process. No usable trace. [Attempt 2 script](attempt2.py).
3. [Attempt 3](capture3.log) used the existing lab environment for PCI bus ordering and CUDA cache, disabled operation offload and added prompt diagnostics. CUDA0 was the RTX 2070 SUPER and CUDA1 was the RTX 2080. Model buffers were 6,209.02 and 6,567.31 MiB respectively. The retry succeeded. Several settings changed together, so the cause of the earlier stall is unresolved.

Capture used b13743, 15/27 layer split weights, GPU layers 99, blocks 23–34 routed expert weights on host, flash attention enabled, Q8_0 K/V, 512 context and 128 batch and microbatch. These capture-specific choices differ from the live launcher. The raw prompt was “Write a JavaScript function for scheduling. Return the implementation only.” followed by a newline. Both sampled blocks used CPU copies of hc_mixed and ffn_moe_topk as the gate and up sources. We verified successful callback data by replay. No uninstrumented logits comparison was performed.

## Measurement and disposition

At 22:29:49 UTC the [driver](replay.py) created run-20261228T222949Z. Native validation ran first, then two separate six-thread Haswell CPU processes. [Progress](replay.log) records Unix timestamps after each timed round. All scheduled trials retained. Both criteria passed. [Report](REPORT.md) documents limitations and the one proposed follow-up. Model provenance comes from the [existing GGUF manifest](../../../work/qwen-assets.json). We used the installed model directly and did not rehash both complete GGUF shards. The matched binary and original BF16 shard were rehashed. The trace and native outputs allow replay checks without a new GPU session.
