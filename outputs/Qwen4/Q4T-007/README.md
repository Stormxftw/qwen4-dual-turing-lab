# Q4T-007 | Reproduction

**Milestone complete.** Capture real activations and routes, validate native projection replay, measure the matched formats, verify errors against BF16 and archive results. [Report](REPORT.md) · [Journal](journal.md) · [Manifest](SHA256SUMS.txt)

Use PowerShell in outputs/Qwen4/Q4T-007 within the existing lab layout, Windows x64 Python 3.12.5, NumPy 2.2.3, requests and matplotlib. Keep assertions enabled. This experiment reuses Q4T-005/backend.py, Q4T-006/fetch.py and encoded.json, work/q4t006 binaries and the Q4T-003 target file. The timed replay also needs the installed Unsloth GGUF and original b13743 DLLs. The capture callback is version-specific. Do not swap ABI versions without rechecking the declarations.

## Check archived data

~~~powershell
$d = 'run-20261228T222949Z'
python -B audit.py $d
python -B verify.py $d
~~~

The audit regenerates reference arrays and summaries from the saved outputs and raw timing files. The cross-check rewrites routes.csv. [First launch](run-20261228T222949Z/time1.csv) and [second launch](run-20261228T222949Z/time2.csv) contain durations in ns. The [trace](trace.npz) contains prompt IDs, target IDs and arrays per block. For each block x has shape 192 × 2048, ids has shape 192 × 8 and gate and up have shape 192 × 8 × 512. The outputs files follow the eight tensors in encoded.json order.

## Repeat using the existing trace

~~~powershell
python -B replay.py
$d = (Get-ChildItem -Directory -Filter 'run-*' | Sort-Object Name -Descending | Select-Object -First 1).Name
python -B audit.py $d
python -B verify.py $d
python -B figure.py $d
~~~

Stop on any failure. The driver creates a new UTC directory. Run one at a time on a quiet host. For fresh GPU capture use a separate copy of this study directory alongside the original, as capture writes trace.npz. Run the following inside that copy before the repeat commands.

~~~powershell
python -B -u capture.py *> fresh.log
Get-Content fresh.log -Tail 5
~~~

Require exit code zero and a final complete line. Archive the new log with the new trace. Capture timings are excluded. Use the recorded trace for an exact input comparison.
