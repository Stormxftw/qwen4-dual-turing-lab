# Q4T-006 | Reproduction and laboratory journal

**Milestone complete.** Verify the matched-source CPU comparison, archive the two launches and report both latency and BF16 fidelity. [Report](REPORT.md) · [Protocol](protocol.md) · [File hashes](SHA256SUMS.txt)

## Journal for 28 December 2026

- Acquisition. [Download log](download.log) uses host local time. [Source metadata](source.json) pins the upstream revision and SHA-256. One 3,221,242,576-byte shard passed verification. [Header](header.json) identifies both BF16 ranges.
- 18:36–18:37 UTC. [Encoding](encoding.log) completed four projections in block and projection order. [Manifest](encoded.json) records tensor offsets, hashes, reference and input fingerprints. [Reconstruction](reconstruction.csv) preserves expert sums. The local matched.bin occupies 1,031,798,784 bytes in work/q4t006 beside the shard.
- 22:20–22:21 UTC. [Benchmark log](progress.log) and [design](run-20261228T222052Z/design.json) capture backend discovery and both fresh processes. The discovery subprocess enumerated CUDA. Only the Haswell CPU backend ran the measured graphs. [First sweep](run-20261228T222052Z/1/times.csv) and [second sweep](run-20261228T222052Z/2/times.csv) preserve nanoseconds. Each folder also contains inputs.json, validation.csv and actual.npy.
- Audit. Both decisions passed. No benchmark launches discarded. Timing dispersion remains a limitation. The workspace has no Git repository, so file hashes provide the local record.

## Repeat from this directory in PowerShell

Use the existing Windows 11 x64 lab tree, Python 3.12.5, NumPy 2.2.3, requests, matplotlib and b13743 DLLs per design.json. Keep assertions enabled. The scripts reuse [Q4T-005 bindings](../Q4T-005/backend.py) and [input generator](../Q4T-005/bench.py). The bindings depend on the pinned DLL ABI.

To recheck the archived data locally with the downloaded shard and matched.bin present, run the following. The audit regenerates summary, paired and accuracy CSVs.

~~~powershell
python -B audit.py run-20261228T222052Z
~~~

To repeat timing with existing encodings, run the following. The driver creates a fresh timestamped directory.

~~~powershell
python -B measure.py
$d = (Get-ChildItem -Directory -Filter 'run-*' | Sort-Object Name -Descending | Select-Object -First 1).Name
python -B audit.py $d
python -B figure.py $d
~~~

For fresh acquisition and encoding use a separate copy of the lab layout to preserve the original evidence. Allow at least 4.3 GB for the two binary inputs. Run these before the timing commands. The first requires network access. The second writes shared reference files and replaces matched.bin.

~~~powershell
python -B fetch.py
python -B encode.py
~~~
