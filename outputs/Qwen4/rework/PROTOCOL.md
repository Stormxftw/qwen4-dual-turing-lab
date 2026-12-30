# Qwen4 Turing rework — protocol (2026-12-30)

Goal: test the changes proposed in the Dec 30 review, in priority order.

1. Quality decision rule: replace exact-string match as a hard gate with a
   functional test suite. New 20-task JS suite (`suite/`) run on tuned and MTP.
2. Reopen MTP: reproduce the archived ~65 t/s MTP-3 config, grade with the
   functional suite and the original 6 prompts, and probe knobs that may
   change verification numerics (F16 KV, draft length, draft cache).
3. Prompt cache for the agent workload: replay archived Pi/Oppi request
   sequences with `cache_prompt` off vs on; measure prefill tokens and wall time.
4. Bottleneck/overhead tests: trim vs no-trim vs `-lm none`; `-tb 8`;
   full-block CPU offload for blocks 24-34 (fewer graph splits); F16 KV.
5. Controls: sample `clocks.sm` every second during each run; fresh server
   per variant; same 6-prompt reference set as archived `engine/` runs.

Not in scope for this pass: new quant downloads, CUDA rebuilds, iGPU display
move, GPU clock locking (needs admin; we only record clocks).

Work is additive: nothing under existing Qwen4 archive folders is modified.
All new evidence goes under `outputs/Qwen4/rework/`.
