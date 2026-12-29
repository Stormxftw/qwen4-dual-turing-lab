# Build and run the isolated server

[Decision and measurements](REPORT.md) · [Journal](journal.md)

Use [Start-Qwen4-Lab.cmd](../Start-Qwen4-Lab.cmd) for the exact-match lab profile. Wait for LAB READY. Endpoint http://127.0.0.1:18988/v1, model qwen4-35b-a3b-ud-q3-k-xl. Ctrl+C stops it. One launcher at a time. [Start-Qwen4-Turing.cmd](../Start-Qwen4-Turing.cmd) remains recommended. No drafting profile was made a default.

## Verify

From this directory on the lab workstation with Python assertions enabled and the original work tree present, the audit reads saved data. The runner starts and stops a local server per argument. The stock label refers to the unmodified Turing runtime.

~~~powershell
python -B audit.py
python -B run.py streams stock
~~~

Use python -B grade.py before auditing fresh trials. It needs Docker with the local node:24-bookworm-slim image. The audit requires the exact Q4T-002 prompts and archived delivery responses. Use python -B figure.py only for the original nine-row comparison. Other trial labels are fast, lookup, mtp13, head, single, three and combined. The fast and combined labels require the patched local/bin build. The mtp label is the failed allocation control. The smoke.py script requires permission to close its own cmd process tree.

## Rebuild

Use an independent copy of the lab tree to preserve the archived DLLs. Requires MSVC 2022 19.44, SDK 10.0.17763.0, CMake and Ninja at the paths in [local.cmd](../../../work/engine/local.cmd). The b13743 CUDA plugin and its runtime dependencies come from the original installation. CUDA compilation is disabled because this server loads that plugin at runtime. The compatible directory also replaces the rebuilt CPU plugin with the release Haswell plugin and libomp. This is an API build without the bundled chat UI or OpenSSL.

In a fresh work/engine directory with the pinned source.tar.gz, local.cmd, patch.py and rebuild.cmd, use PowerShell. Check each build exits successfully. The scripts write source and build files relative to that directory.

~~~powershell
tar -xf source.tar.gz
.\local.cmd
New-Item -ItemType Directory control,compatible
Copy-Item local/bin/ggml-cpu.dll,local/bin/ggml-base.dll,local/bin/ggml.dll control
.\rebuild.cmd profile
python -B ../../outputs/Qwen4/engine/run.py profile
.\rebuild.cmd fast
Get-ChildItem local/bin -File | Where-Object Name -ne 'ggml-cpu.dll' | Copy-Item -Destination compatible
Copy-Item ../runtime/b13743-cuda12.4/ggml-cpu-haswell.dll,../runtime/b13743-cuda12.4/libomp.dll compatible
~~~

The profile step rewrites the scheduler, and the fast step restores it from original before applying the CPU patch. Do not rebuild a running instance. Run kernel.py separately for the isolated control-versus-modified replay using NumPy and the Q4T-007 trace. The zero-edit release files reside separately under work/runtime.
