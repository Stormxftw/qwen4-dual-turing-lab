# Qwen4 on dual Turing GPUs

Can quantization-aware expert placement improve heterogeneous CPU/GPU inference for dynamically quantized mixture-of-experts models on memory-constrained consumer hardware?

This research snapshot follows the Qwen4-35B-A3B UD-Q3_K_XL experiments from inference placement through autonomous coding on an RTX 2080 and RTX 2070 SUPER. Dates and times follow the lab machine. Each result belongs to the configuration recorded for that experiment.

## Start here

- [MTP fast profile and prompt caching](outputs/Qwen4/rework/REPORT.md). On a new 20-task / 220-test functional suite, tuned and MTP-3 both passed 218/220 tests while MTP-3 cut suite wall time 109.4 s to 79.1 s (35.2 to 51.8 tokens/s). MTP-3 with F16 KV passed the archived six-prompt set 52/52. [Start-Qwen4-MTP.cmd](outputs/Qwen4/Start-Qwen4-MTP.cmd) is the new fast 4K profile; enable `cache_prompt` for 8K agent runs (66% less prefill on the archived Pi repair replay).
- [Autonomous work order repair](outputs/Qwen4/workorder-repair/README.md). Both agents passed all 78 checks per width at 8K. Oppi retained a previously mispriced total until the order was saved again.
- [Work order experiment](outputs/Qwen4/workorders/README.md) and [comparison](outputs/Qwen4/workorders/comparison.csv). Both agents built usable demos at 8K. Both missed the mobile width requirement and two supplemental currency cases.
- [Qwen4 lab notebook](outputs/Qwen4/README.md), [Q4T-007 journal](outputs/Qwen4/Q4T-007/journal.md), [placement](outputs/Qwen4/tuned.py), [engine patches](work/engine) and [runtime experiments](outputs/Qwen4/engine).
- [Protected drafts](outputs/Qwen4/trial07/README.md), [Oppi setup](outputs/Qwen4/oppi/README.md) and [prior comparisons](outputs/Qwen4/oppi/REPORT.md).

Download or clone the repository to open Replay.html locally or run the preview commands described in the work order report. Previewing the generated apps requires Python and a browser. Inference also requires the pinned Windows runtime, CUDA hardware, model shards and Docker images. See [model manifest](work/qwen-assets.json) and the lab notebook. The shared Arete-Baseline.py contains runtime helpers used by Qwen4.

## Preservation boundary

ARCHIVE-SHA256.txt covers every other tracked file. From the repository root use sha256sum -c ARCHIVE-SHA256.txt with GNU coreutils. Historical hashes and paths in notebooks describe the original machine. Local profile names and GPU identifiers were redacted where detected and some log encodings normalized. Some original links target local-only artifacts.

Weights, tensor extracts, executables, dependency trees, duplicate ZIPs, most screenshots, large logs, historical checksum lists, third-party ABI headers and the full upstream checkout are omitted. This is a research archive. No clean-machine inference replication was performed. The bundled Oppi launcher and extension come from [Hugging Face Oppi](https://github.com/huggingface/oppi/tree/7524422) under its [Apache 2.0 license](outputs/Qwen4/oppi/upstream/LICENSE).
