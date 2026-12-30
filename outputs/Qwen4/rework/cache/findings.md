# Prompt-cache replay: candidate sessions, expected win, runbook

Archives were read-only; no llama-server was launched, port 18988 and GPUs were never touched. Mock test used 127.0.0.1:18999 only.

## Candidate sessions (archived totals from `expected.py`)

| Session (`outputs/Qwen4/...`) | Calls | Summary calls | Input tok | Output tok | Prefill s | Decode s | Wall s |
|---|---:|---:|---:|---:|---:|---:|---:|
| `workorder-repair/build/Pi` | 4 | 0 | 14,653 | 983 | 81.796 | 26.113 | 139.953 |
| `workorder-repair/build/Oppi` | 3 | 0 | 8,838 | 1,126 | 53.965 | 29.705 | 109.984 |
| `workorder-cross/build/Pi` | 18 | 4 (turns 3,5,14,17) | 69,351 | 7,312 | 351.481 | 231.318 | 616.609 |
| `workorder-cross/build/Oppi` | 3 | 0 | 7,447 | 635 | 51.690 | 20.851 | 113.032 |
| `workorder-cross/build/interrupted-Oppi` | 3 (+1 aborted) | 0 (+1 aborted) | 7,447 | 740 | 64.778 | 32.406 | n/a |

Prefill/decode come from `ledger.csv` where present (equals response `timings` on every completed turn); `interrupted-Oppi` has no ledger, so response timings were used. Its 4th call is the aborted summarisation call (request only, no response). All archived requests had `cache_prompt: false`.

## Expected cache behaviour with `cache_prompt: true` (estimates)

| Session | Full-prefix continuations | Resets | Est. cached tok | Est. uncached tok | Est. hit | Est. prefill saved s | Est. prefill left s |
|---|---:|---:|---:|---:|---:|---:|---:|
| `workorder-repair/build/Pi` | 3/3 | 0 | 9,287 | 5,366 | 63.4% | 44.430 | 37.366 |
| `workorder-repair/build/Oppi` | 2/2 | 0 | 2,649 | 6,189 | 30.0% | 13.046 | 40.919 |
| `workorder-cross/build/Pi` | 9/17 | 8 | 36,951 | 32,400 | 53.3% | 172.257 | 179.224 |
| `workorder-cross/build/Oppi` | 2/2 | 0 | 2,649 | 4,798 | 35.6% | 14.265 | 37.426 |
| `workorder-cross/build/interrupted-Oppi` | 2/2 | 0 | 2,649 | 4,798 | 35.6% | 17.954 | 46.824 |

Method: on every continuation turn the request's message list starts with the *entire* previous request's message list, so the KV cache holds the previous prompt plus its generated reply: `cached ~= min(prompt_n, prev prompt_n + prev predicted_n - 1)`, new work `~= prompt_n - cached`. The 8 resets in `cross/Pi` are 4 summary calls (different system prompt) + 4 post-summary rebuild turns (0 shared messages), so cached `~= 0`. Saved seconds = `prompt_ms * cached/prompt_n` per turn: linear and rough; the replay measures the real numbers.

## Demo picks

- **Short: `workorder-repair/build/Pi`** (4 calls: 1591, 1833, 5398, 5831 prompt tokens). Pure continuation chain, 3/3 turns are exact prefix extensions, no summaries; est. 63.4% of prompt tokens reusable (~44 s of its 81.8 s prefill). Backup: `workorder-repair/build/Oppi` (3 calls, same shape, 30.0% est. hit).
- **Long: `workorder-cross/build/Pi`** (18 calls, the only long session). Shows both regimes: turns 6->13 are one chain of 7 continuations (estimated 34-252 uncached tokens per turn), while the 4 summary calls and 4 post-summary rebuilds (turns 3,5,14,17 and 4,6,15,18) reset the cache. 69,351 input tokens, 351.5 s prefill, summaries alone 30.7% of wall; est. 53.3% hit (~172 s prefill saved).

## llama.cpp source check (`work/engine/llama.cpp-7635c1fd4`)

- `cache_prompt` (bool, default true) is per-request on `/v1/chat/completions`: `tools/server/server-schema.cpp:33`, `server-task.h:83`, applied at `server-context.cpp:4485` (inside `handle_completions_impl`, used by the OAI chat route at ~:6509-6520).
- `n_cache_reuse` (int, min chunk size for KV-shift chunk reuse, 0=off) **is also a per-request field in this build**: `server-schema.cpp:69-71`, defaults from server params at `:499`, evaluated at `server-context.cpp:5848`, used at `:4505-4542`. Requirements: `cache_prompt` true, shiftable memory, no multimodal, slot cells not shared. The key name is `n_cache_reuse`; `cache_reuse` alone is not a request field.
- If the body omits it, the server flag `--cache-reuse N` (`common/arg.cpp:3788`) sets the default. `replay_cache.py --cache-reuse N` injects `n_cache_reuse` per request; by default it is not sent. After a mid-prompt edit >N tokens, `n_cache_reuse` can recover the tail via KV shifting on top of prefix reuse.

## Mock verification (no GPU, no real model)

`python -B test_replay.py` starts `mock_server.py` on 127.0.0.1:18999 and passes 186 checks: output schema + summary arithmetic, numeric turn order, defaults injected only when absent, `stream:false` and `cache_prompt` toggling verified from the mock's request log, token conservation on/off, 3/3 content-hash matches on a synthetic session, 0/4 on real archived requests (mock text differs), missing `response.json` -> null, dead-port / HTTP 404 / `--stop-on-error`. Artifacts in `mock_test/`.

## Commands for the main agent (real server already running)

```powershell
cd G:\codexprojs\2026-12-28\arete-turing\outputs\Qwen4\rework\cache
$Q = "G:\codexprojs\2026-12-28\arete-turing\outputs\Qwen4"
# Short demo. --cold-start = one uncounted tiny ping so leftover slot KV cannot warm turn 1.
python -B replay_cache.py --session "$Q\workorder-repair\build\Pi" --mode on  --cold-start --out results\repair-Pi-on.json
python -B replay_cache.py --session "$Q\workorder-repair\build\Pi" --mode off --out results\repair-Pi-off.json
# Long demo
python -B replay_cache.py --session "$Q\workorder-cross\build\Pi" --mode on  --cold-start --out results\cross-Pi-on.json
python -B replay_cache.py --session "$Q\workorder-cross\build\Pi" --mode off --out results\cross-Pi-off.json
# Optional KV-shift chunk-reuse experiment (per-request n_cache_reuse), and expected numbers
python -B replay_cache.py --session "$Q\workorder-repair\build\Pi" --mode on --cold-start --cache-reuse 256 --out results\repair-Pi-on-reuse256.json
python -B expected.py --json expected_report.json > expected_report.txt
```

Defaults match the spec (`--base-url http://127.0.0.1:18988/v1`, `--model qwen4-35b-a3b-ud-q3-k-xl`); `--out` parents are created, progress goes to stdout, exit code is 1 if any call failed. `--stop-on-error` stops at the first failure; default continues.

## Notes for interpreting the real results

- `on` uses `--cold-start`: turn-01 `cache_n` should be 0 or a few template tokens; without it, the previous run's last turn (same prefix chain) or another 18988 user can warm turn 1 on the single-slot server.
- `prompt_n` = uncached tokens actually processed, `cache_n` = reused tokens. Expect `prompt_n + cache_n` on/off to be nearly equal per turn; small differences are tokenizer/chat-template effects.
- Exact match compares sha256 of `choices[0].message.content`; tool-call-only turns have empty content, so `matches_archived_strict` (content + sorted `tool_calls` + `finish_reason`) is the meaningful deterministic check. Greedy `temperature 0, seed 42`; rare misses can come from batch-size-dependent float rounding.
- Optional `--cache-reuse N` only matters after mid-prompt edits; plain continuation turns already reuse everything via `cache_prompt`.
