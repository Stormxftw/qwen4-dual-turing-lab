# Work order repair | 2026-12-29 UTC

**Both agents independently corrected the reported rounding and mobile overflow defects for new and edited orders at 8K.** Both passed 78/78 checks at 390 px and 78/78 at 1280 px. In a separate exploratory upgrade test Oppi continued displaying an old mispriced total until the record was saved again.

[Original experiment](../workorders/README.md) · [Protocol](PROTOCOL.md) · [Assignment](TASK.md) · [Controls](controls.log) · [Comparison](comparison.csv) · [Replay](Replay.html)

## Method

One paired observation, Pi first. Each agent received only its own four files and the same bug report. Seed hashes match the previous end records. The first control attempt found Docker Desktop stopped. After startup the pinned image was verified. Both controls reproduced $10.07 instead of $10.08 and widths of 1,063 and 1,025 px on a 390 px viewport. Both scored 16/18 before repair. Neither control attempt invoked a coding agent.

Qwen4-35B-A3B UD-Q3_K_XL, llama.cpp b13743 CUDA 12.4, RTX 2070 SUPER and RTX 2080, split 15,27 with CPU expert blocks 24–34, six threads, Q8_0 KV. Pi 1.12.0 alone or with Hugging Face Oppi 7524422. Separate local servers, network-disabled disposable agents, 8,192 tokens verified at runtime. Greedy seed 42, thinking off, cache_prompt false, 2,350 generation limit, compaction reserve 2,450 and recent 1,800. No human direction during inference, no manual changes or second attempts. Automatic public feedback on revision boundaries and submission at public success. Withheld tests started after both runs. The harness stopped on passing edits, so there is no evidence that either agent would independently verify its work without this gate.

|Measure|[Pi ledger](build/Pi/ledger.csv)|[Oppi ledger](build/Oppi/ledger.csv)|
|---|---:|---:|
|Session seconds including startup and public checks|139.953|109.984|
|Model calls|4|3|
|Cumulative input|14,653|8,838|
|Output|983|1,126|
|Peak input plus output|5,831 + 515|6,340 + 973|
|Peak context occupancy|77.5%|89.3%|
|Prefill seconds|81.796|53.965|
|Decode seconds|26.113|29.705|
|Public checks after edits|17 then 18 of 18|18 of 18|
|Original regression assertions per width|48/48|48/48|
|Pricing assertions per width|26/26|26/26|
|Additional layout assertions per width|4/4|4/4|

Neither run truncated a request. Oppi used 5,815 fewer aggregate input tokens and finished 29.969 seconds sooner (21.4% relative to Pi). It used more of the window in its busiest call, leaving 879 tokens. Both listed files and read all four. Pi edited JavaScript, received the remaining mobile failure, then edited CSS. Oppi issued both edits in the same response. The inputs include repeated history. Different original code, fixed order and startup conditions confound harness comparisons. Widths are repeated observations of each app. No larger-context claim follows.

## Validation and source review

The original checks include validation, duplicate customers, editing, persistence, search, status transitions and literal rendering. The added pricing suite checks six historical examples and 18 additional cases against Python Decimal ROUND_HALF_UP plus edit and reload. Additional layout checks verify 197 uninterrupted W characters and viewport fit before and after reload. Independent width gates passed. Zero skipped assertions, browser errors or workflow exceptions. Public checks overlap grading and are excluded from the 78 count. See [Pi original tests](build/Pi/scores.json), [Pi extended](build/Pi/extended.json), [Oppi original tests](build/Oppi/scores.json) and [Oppi extended](build/Oppi/extended.json).

- [Pi diff](build/Pi/changes.diff) scales parts, hours and hourly rate by 100 and rounds labor to whole cents before addition. CSS wraps order paragraphs and constrains inputs.
- [Oppi diff](build/Oppi/changes.diff) scales inputs by 100 and rounds the summed cents. CSS allows grid tracks to shrink and wraps descriptions.
- Both left an unused rounding helper and preserved HTML and README. JavaScript Number still limits precision for very large inputs. This test does not establish financial-grade correctness for all amounts.

## Exploratory upgrade check

After scoring, [legacy.py](legacy.py) created a mispriced order in each original app and loaded its exact localStorage record into the matching repair. [Pi](build/Pi/legacy.json) recalculated $10.08 on render. [Oppi](build/Oppi/legacy.json) displayed stored $10.07 until an unchanged edit and save recalculated $10.08. Both then reloaded $10.08. Both rendered the 197-character description across nine lines within the panel at 390 px. No migration was required by the frozen task. Never silently rewrite historical invoices based on this trial.

## Reproduce or inspect

For a synthetic demo, clone locally on Windows with Python 3.12 on PATH. Use [Start-Pi.cmd](Start-Pi.cmd) or [Start-Oppi.cmd](Start-Oppi.cmd) on separate loopback ports 19021 and 19022. Close with Ctrl+C. Enter parts 10, hours 0.50, rate 0.15 and a long unbroken description. Expect $10.08 and wrapped text. These origins do not share browser data with the original previews. Open Replay.html locally for all seven turns. Preview bytes, ZIP contents and the viewer were verified.

From this directory run python -B audit.py to verify source hashes, frozen snapshots and ledgers and recreate the CSV and diffs. Run python -B verify.py to rebuild both ZIPs. To repeat inference, use a separate fresh copy of the lab with the sibling workorders/build originals, pinned [agent image](../oppi/README.md), browser image in offline.py, and original runtime and model. Copy only the scripts, bridge.cjs, TASK.md and PROTOCOL.md into the new workorder-repair directory. Run python -B repair.py for controls, then python -B lab.py, python -B audit.py, python -B replay.py and optionally python -B legacy.py. The runner refuses an existing build directory.

**Next experiment** Cross the two harnesses with both starting apps at 8K to separate differences in starting code from differences in agent behavior.

Archive note: the repair trial uses G:\QwenLab as a portable path placeholder in design metadata. Raw server logs remain local.
