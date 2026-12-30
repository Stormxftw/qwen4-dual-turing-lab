# Qwen4 Turing rework — results (2026-12-30)

Additive follow-up to the Qwen4 research archive. Nothing in the existing archive was modified.
Work root: `outputs/Qwen4/rework/`.

## 1. Executive summary

1. **MTP is not a quality regression; the old exact-match gate was misfiring.**
   On a new 20-task / 220-test functional suite, tuned placement and MTP-3 both scored
   **19/20 tasks and 218/220 tests** (the same single failure: `addBinary` edge cases).
   MTP cut suite wall time **109.4 s → 79.1 s** and raised mean decode **35.2 → 51.8 t/s (+47%)**.
   On the archived 6-prompt set, MTP-3 with Q8_0 KV still flipped the known knife-edge `unpack`
   prompt (49/52), but **MTP-3 with F16 KV passed all six prompts functionally (52/52 tests) at 51.5 t/s**.
2. **Prompt caching is the big agent-workload win.** Replaying the archived 4-call Pi repair
   session at 8K with `cache_prompt: true` cut uncached prefill tokens **14,653 → 5,798**,
   prompt-processing time **85.7 s → 29.1 s (−66%)**, and total replay wall **112.6 s → 50.4 s (−55%)**
   at a 60.4% cache-hit rate. The 18-call Pi crossover replay reused **39,175 of 69,351 input tokens**
   (56.5% hit). Caveat: 4 of 18 cached turns produced different text (prefill batch numerics);
   an end-to-end agent trial is needed before making it default.
3. **Mechanism checks and dead ends.** Loading MTP but forcing zero drafts (`--spec-draft-p-min 1.01`)
   reproduced all 6 reference answers exactly, so the MTP head itself does not change batch-1 math;
   the divergence is batch/kernel numerics of verifying 2–4 tokens at once, and KV quantisation
   contributes (F16 KV fixes `unpack`). Full-block CPU offload is much slower (12.6 t/s, 5/6);
   the `-ub 1` single-token verification hack crashes with a GGML assert; `--load-mode none`
   was slow in its one trial. Trim/no-trim and `-tb 8` results were noisy (see limitations).
4. **New launcher delivered:** `rework/Start-Qwen4-MTP.cmd` (MTP-3 + F16 KV, 4K context, exact
   `mtp3_f16kv` config that passed the 6-prompt functional set and the 20-task suite at 19/20).

## 2. Runs (6-prompt archived reference set, fresh server per variant)

Current machine ran roughly 8% slower than yesterday's archive (background desktop/GPU0 memory
grew 664 → 968 MiB and clocks swung ~1267–1627 MHz). Use within-day comparisons.

| Variant | Mean decode t/s | Mean prompt t/s | Exact /6 | Functional /6 | Notes |
|---|---:|---:|---:|---:|---|
| tuned (trim) | 40.0 | 118.5 | 6 | 6 (52/52) | control, matches archive outputs |
| mtp3 (Q8 KV) | 53.0 | 94.1 | 4 | 5 (`unpack` 9/12) | +32.5% vs tuned control; archive had 43.4→65.4 (+50.8%) |
| mtp3 + F16 KV | 51.5 | 95.8 | 2 | **6 (52/52)** | `unpack` 12/12; functional pass, text not byte-identical |
| mtp3 zero-draft control (`p-min 1.01`) | 18.1 | 71.7 | 6 | 6 | proves MTP load itself doesn't change batch-1 output; slow because drafts are wasted |
| tuned no-trim | 34.1 | 99.4 | 6 | 6 | noisy window; not interpretable alone |
| tuned `--load-mode none` | 26.6 | 139.0 | 6 | 6 | slower in single trial; not promising |
| tuned `-tb 8` | 31.0 | 100.2 | 6 | 6 | noisy window; no clear prefill gain |
| tuned full-block CPU (blocks 24–34) | 12.6 | 63.9 | 2 | 5 | CPU attention is far too slow; rejected |
| mtp3 `-ub 1` single-token hack | — | — | — | crash | `GGML_ASSERT(n_outputs_max <= cparams.n_outputs_max)` on first request |

Evidence: `rework/runs/*/summary.json`, per-prompt JSON, `server.log`, `clocks.jsonl`.

## 3. New 20-task functional suite (220 tests, Node harness)

Run once per config, same server load as the reference set:

| Config | Tasks fully passed | Tests passed | Suite mean decode t/s | Suite wall s |
|---|---:|---:|---:|---:|
| tuned | 19 / 20 | 218 / 220 | 35.2 | 109.4 |
| mtp3 (Q8 KV) | 19 / 20 | 218 / 220 | 51.8 | 79.1 |
| mtp3 + F16 KV | 19 / 20 | 218 / 220 | 47.8 | 97.4 |

Both configs fail the exact same `addBinary` cases (`"010"` instead of `"10"`). Across the suite,
12/20 model answers are byte-identical between tuned and MTP-3; 8 differ in implementation but
only the shared `addBinary` defect fails any test. Suite files: `rework/suite/` (references 20/20,
mutants rejected 40/40).

## 4. Prompt-cache replay (archived 8K Pi sessions, tuned server at `-c 8192`)

| Job | Calls | Uncached prompt tokens | Cached tokens | Hit rate | Prompt ms | Wall s |
|---|---:|---:|---:|---:|---:|---:|
| repair-Pi, cache off | 4 | 14,653 | 0 | 0% | 85.7 | 112.6 |
| repair-Pi, cache on | 4 | 5,798 | 8,855 | 60.4% | 29.1 | 50.4 |
| cross-Pi (18 calls), cache on | 18 | 30,176 | 39,175 | 56.5% | 151.9 | 355.9 |
| cross-Pi archived (cache off) | 18 | 69,351 | 0 | 0% | 351.5 | 616.6 |

Caveat: cache-on replay produced different text hashes from the archived responses on 4/18
crossover turns (turns 3, 7, 9, 16) despite identical requests; prefill batching changes numerics.
Cache-off replay also differs on tool-call IDs (server-generated), so compare content only.
Scripts/results: `rework/cache/`, `rework/runs/20261230T175445Z-cache/`.

## 5. Mechanism note (from source analysis)

MTP verifies `n_draft+1` tokens (2–4) in one graph/ubatch; on Turing this selects different MMVQ
kernel instances than single-token decode and a different Flash-Attention tile. `-ub` cannot split
the verify batch because the hybrid-memory guard requires `n_ubatch > n_max+1`. Full source
citations are in `rework/analysis/mtp_notes.md`. The F16-KV result points at quantised-KV/FA
interaction as a contributing factor; not yet isolated to one kernel.

## 6. Recommendations

1. Use `rework/Start-Qwen4-MTP.cmd` (MTP-3 + F16 KV, 4K) as the fast interactive profile; keep
   `Start-Qwen4-Turing.cmd` as the exact-output fallback. Greedy text can differ on knife-edge
   prompts, but functional parity held on both suites (218/220 vs 218/220; 52/52 on the archived set).
2. Turn on `cache_prompt: true` in the Pi/Oppi agent harness (8K, Q8 KV). A controlled agent trial
   on Binwise/Wayfare (cache on vs off, optionally with MTP at 8K) is the next step to confirm the
   prefill win end-to-end.
3. Re-test trim vs no-trim in a quiet window: after `EmptyWorkingSet`, the first real prompt on a
   fresh server took 18.5 s (cold page-in) vs 8.4 s for the same 1,591-token prompt once warm.
4. Do not pursue: full-block CPU offload, `-ub 1` verification hack, `--load-mode none`.
5. Not tested this pass: new quant download, native SM75 CUDA rebuild, clock locking (needs admin),
   iGPU display move, logprob capture at the first divergent token.

## 7. Limitations

Single runs per variant (no interleaved repetitions), one fixed seed/temperature, 20 synthetic tasks,
background GPU0/desktop load drift, no admin rights to lock clocks. All decode-speed comparisons
are best interpreted as within-day relative effects alongside the archived numbers.
