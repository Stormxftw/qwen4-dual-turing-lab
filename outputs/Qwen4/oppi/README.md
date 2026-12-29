# Oppi | Local Qwen4 repair tests

**Project default for new lab runs.** [Run Binwise with Oppi](Start-Oppi.cmd) · [Results](REPORT.md) · [Comparison CSV](comparison.csv). The archived Trial 07 runner is unchanged and remains available for protected drafts.

## Use

Run from the oppi directory with Docker Desktop, the project images, Python 3.12, both GPUs and the existing model path available. The first command validates the local image without starting inference. Each new run gets a fresh directory. Both existing fixtures are supported. The command file defaults to Binwise and accepts the same arguments.

~~~powershell
python -B start.py --check
python -B start.py Binwise
python -B start.py Wayfare
python -B start.py Binwise --compare
~~~

The default uses the official extension. Comparison mode adds unmodified Pi from the same image. A run starts a private llama-server on localhost port 18988, verifies its 8192 context setting, then shuts down the process it started. Public checks run on each observed changed snapshot at model request boundaries and on exit. A passing snapshot ends the session before further generation. Final scores include withheld cases after both arms finish. Inspect scores.json and end.json under each arm, plus the app subfolder. Check all score groups for ok=true. An exit without passing is an unsuccessful run. No source is deployed. This is a fixture runner, not a desktop-wide replacement for Pi.

## Pinning and update policy

Verified [Hugging Face Oppi](https://github.com/huggingface/oppi/tree/75244224628a5881d79fd652ff1b0133a7308c80) at HEAD 75244224628a5881d79fd652ff1b0133a7308c80, package 0.1.0. Checked npm latest for @earendil-works/pi-coding-agent on the experiment date. The project uses 1.12.0. The [published setup](https://huggingface.co/blog/harness-hub/introducing-oppi-a-pi-plugin-optimized-for-the-har) used Pi 1.2.0. The published lock build remains separate as q4t-oppi:7524422. No global install or personal settings were changed. Refresh versions between experiment series only. Do not auto-update inside a series.

Current image q4t-oppi:7524422-pi1.12.0 was built using Dockerfile, current/lock and verbatim upstream bin and extension directories. Node 24.22.3 bookworm-slim. Image ID is pinned in bridge.py. Both the extension and package-lock SHA-256 inside the container matched their workspace copies. Rebuild only if needed with the following commands. A rebuilt manifest can differ. Inspect and record the image digest before changing the pinned ID.

~~~powershell
docker build -t q4t-oppi:7524422-pi1.12.0 -f Dockerfile current
docker image inspect q4t-oppi:7524422-pi1.12.0 --format '{{.Id}}'
python -B bridge.py
~~~

## Local execution boundary

[Bridge](bridge.py) runs network-disabled, read-only, disposable Docker as uid 1000 with no host mounts, no added capabilities, a writable 128 MiB tmpfs, 1 GiB memory and two CPUs. Oppi shell commands have a 45 s default timeout, 3500-character head/tail output and a 20-minute outer session watchdog. Pi's native tool defaults differ. Only text blocks are accepted. [Container relay](bridge.cjs) presents a loopback chat endpoint and communicates with the host via standard input/output. [Host runner](lab.py) fixes the model and endpoint, wraps nonstreamed llama.cpp responses as chat completion events, and collects only the original filenames. Separate offline Chromium containers run the frozen browser checks. No cloud inference or real API key. Tools run in the same disposable environment as Pi, so this is for trusted lab fixtures, not adversarial code.

The host enforces greedy generation, seed 42, no thinking or prompt reuse, 2350 output tokens per request and 24 inference requests maximum. Pi compaction is configured with 2450 reserve tokens and 1800 recent tokens. No guarantee that compaction handles every oversized single turn. Oppi uses its own shell, read, edit and write. The numbered editor, automatic draft diffs and revision protection from Trial 07 are not present. Keep the archived [protected recovery experiment](../trial07/README.md) as the fallback.
