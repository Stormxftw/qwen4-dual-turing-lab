# Qwen4 Fast | Deployment check

Run [Start-Qwen4-Fast.cmd](../Start-Qwen4-Fast.cmd) in the existing workspace. Wait for FAST READY. Point the client at http://127.0.0.1:18988/v1 using model qwen4-35b-a3b-ud-q3-k-xl. Press Ctrl+C to stop. Only run one launcher at a time.

Fast reads the local GGUF metadata using the pinned b13743 GGML bindings from Q4T-005. It checks all 40 routed blocks and requires 24–34 to be the first eleven with IQ4_XS gate/up and Q4_K down. It checks the GPU pair in PCI bus order, warns about low free VRAM, uses the Turing placement, releases the server working set once and submits a synthetic uncached prompt before announcing readiness. This moves some work to startup and tests both prefill and decode. A successful probe cannot guarantee memory for every request. The 7,000/7,800 MiB warnings are advisory estimates. No weights, sampling settings, KV formats, runtime binaries or kernel code changed.

The shared serving helper now accepts a label, optional command and startup hook. [Turing](../Start-Qwen4-Turing.cmd) retains its prior placement with no additional probe. [Stock](../Start-Qwen4.cmd) uses automatic fit. This workspace uses Windows x64, Python 3.12, nvidia-smi, both installed model shards and the existing relative folder structure.

## Decisions, 28 December 2026 UTC

- 22:36:53 Turing first pass averaged 32.64 tokens/s. Display GPU free memory dipped to 221 MiB at request boundaries.
- 22:38:18 moving block 34 fully onto CUDA with split 15/27 failed during the first prompt. GPU 1 ran out of memory allocating cuBLAS workspace after the HTTP health check passed.
- 22:38:57 and 22:39:55 moving only the block 34 down projection to CUDA averaged 43.78 and 43.87 tokens/s. The first apparent win over Turing disappeared on reversal. The five identical responses took 26.705 versus 26.721 seconds, with 144 MiB less free on the 2080. The other answer differed. Sandboxed shutdown failed after all requests. The verified test tree was stopped separately and results.json rebuilt from the saved request records. The harness now saves results before cleanup.
- 22:41:26 Turing reverse pass averaged 44.46 tokens/s and finished in 30.02 s. The desktop had more headroom. 22:42:34 eight threads averaged 42.27 and took 31.51 s. Retain six.
- 22:43:38 automatic fit averaged 39.27 tokens/s and took 34.58 s.
- 22:44:49 ten CPU blocks at split 16/26 averaged 43.60 tokens/s and took 30.18 s, with less display headroom. Retain eleven CPU blocks and 15/27.

Earlier directories labeled fast are candidates. Each start.json pins its actual arguments. Final release measurements follow below.

## Final launcher check

[Fast 22:46:42 UTC](20261228T224642Z-fast-cmd/results.json) passed its 229-input, two-output probe before FAST READY. After an excluded scheduling warm-up, six uncached greedy code requests averaged 42.48 decode tokens/s and took 31.71 seconds. All six outputs exactly matched [Turing](20261228T224126Z-tuned-cmd/results.json). [Fast](20261228T224642Z-fast-cmd/grades.json) and Turing passed 52/52 isolated examples. [Stock](20261228T224338Z-stock/grades.json) passed 49/52, with three misses on unpack.

[Raw comparison](comparison.txt). Fast versus stock was +8.17% mean rate and −8.30% summed HTTP time. Five outputs differed and total generation was 1,109 versus 1,127 tokens. On the identical 412-token scheduling answer Fast took 11.29 versus 12.56 seconds (−10.08%). Turing took 10.78 seconds on that answer and 30.02 seconds overall. The final Fast run took 5.63% longer than Turing overall. The two use identical inference arguments. The probe adds startup work. No incremental throughput gain over Turing was established. Desktop activity varied and these timings exclude startup, the probe and the first full scheduling answer. Functional examples are limited regression checks.

## Verification commands

From outputs/Qwen4 with default Python assertions, run the following on an idle host with the port free. The launcher check needs Windows permission to stop the child process tree it starts. The grader requires the existing local Docker Node image and runs generated snippets in restricted containers without networking. The archived stock grader exits nonzero for the three recorded failures.

~~~powershell
python -B check_fast.py fast-cmd
python -B compare_fast.py delivery/20261228T224338Z-stock delivery/20261228T224642Z-fast-cmd
python -B grade_fast.py delivery/20261228T224642Z-fast-cmd
~~~

Use the fresh timestamped directory printed by the first command in place of the archived Fast directory for a new comparison. Test servers were stopped and port 18988 verified available.
