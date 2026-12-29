# Q4T-003 | Expert placement with a fixed token sequence

28 December 2026 · Qwen4-35B-A3B UD-Q3_K_XL · One dual-Turing Windows workstation

[Prospective protocol](protocol.md) · [Laboratory journal](journal.md) · [Materials and reproduction](README.md) · [Raw runs](run-20261228T174808Z/) · [Study inputs](run-20261228T174808Z/design.json)

## Results

**Moving the nine exchanged CPU expert blocks later raised fixed-token decode from 28.04 to 31.94 tokens/s (+13.9%).** Direction replicated in both pairs. The separate 40 tokens/s threshold failed. All eight continuations matched the same 192 IDs, giving 1,536 verified target positions. Every timed request had zero cached prompt tokens.

![Fixed workload and first decoder token divergence](run-20261228T174808Z/figure.png)

| Launch | Fixed run 1 | Fixed run 2 | Mean tokens/s | Chat tokens/s | Available GiB | 2070 / 2080 SM MHz |
|---|---:|---:|---:|---:|---:|---:|
| P1 | 27.96 | 27.62 | 27.79 | 31.40 | 14.69 | 1215 / 1170 |
| L1 | 31.66 | 32.29 | 31.98 | 35.52 | 14.05 | 1372.5 / 1372.5 |
| L2 | 32.63 | 31.18 | 31.90 | 35.97 | 14.11 | 1365 / 1335 |
| P2 | 27.91 | 28.69 | 28.30 | 31.22 | 14.78 | 1200 / 1140 |

L improved by 15.1% in pair one and 12.7% in pair two. The table lists minimum available system RAM and median GPU clocks during fixed requests. Both GPUs clocked higher with L. Whether clock changes explain any of the timing gap or follow from changes in utilization remains unresolved. In free generation, mean instrumented rates were 31.31 versus 35.74 tokens/s.

## Where answers diverged

All four launches passed 44/44 examples per launch. The repeated outputs were graded once per distinct task and source. Each configuration reproduced all five complete top-five traces across launch order reversal. All four historical scheduling warm-ups still matched.

| Task | First score change | First rank change | First different chosen token |
|---|---:|---:|---|
| Binary search | 1 | 1 | None |
| String decoder | 1 | 3 | 65, let versus const |
| Retry history | 1 | 1 | None |
| Rotation | 1 | 1 | 1, Markdown fence versus function |
| Minimum coins | 1 | 1 | None |

Both pairs had exactly these divergence points. Each row compares paired outputs on the same history. For the decoder, P chose the space-prefixed let token (ID 1042, 58.5%) and L chose the space-prefixed const token (ID 713, 47.2%). The top-two log probability margin narrowed from 0.600 to 0.134. This is a concrete change in preference after 64 identical tokens. Both programs handled the single-digit cases missed by the Q4T-002 stock configuration. Neither P nor L here is that stock configuration. [P1 trace](run-20261228T174808Z/P1/unpack.json) · [L1 trace](run-20261228T174808Z/L1/unpack.json)

## What changed

We used the same llama.cpp build, quantized files, PCI order, 15/27 layer split, six CPU threads and one post-load working-set release throughout. The only model configuration change was the tensor override expression. P and L each kept three expert blocks (37–39) in common on CPU. Within the RTX 2080 region, the nine other CPU blocks moved across a quantization boundary.

| Measured from loader logs | P, earlier | L, later |
|---|---:|---:|
| Exchanged CPU blocks, inclusive | 15–23 | 24–32 |
| Exchanged gate and up tensors | IQ3_S | IQ4_XS |
| Down projections | Q4_K | Q4_K |
| Routed expert tensors assigned to host | 36 | 36 |
| CPU expert buffers, MiB | 4524 | 4992 |
| RTX 2070 SUPER model buffers, MiB | 6209.02 | 6209.02 |
| RTX 2080 model buffers, MiB | 6983.31 | 6515.31 |

Each of nine exchanged blocks has two projections that increase from 110 to 136 MiB on the CPU. The resulting 468 MiB difference agrees with the observed decrease on the 2080. This is a placement-policy comparison at equal block count. The number of bytes, position, expert routing and available GPU memory still vary together.

## How to read the result

[Launch records](run-20261228T174808Z/launches.csv) give equal weight to two fixed continuations per server. The grammar makes the model consume a matched sequence despite potential greedy divergence. The fixed decoder path includes grammar processing. The separate [five-task chat measurements](run-20261228T174808Z/chats.csv) include reporting five alternatives for every generated token. Both measurements differ from the uninstrumented 11-block launcher in Q4T-002. They cannot establish that the everyday launcher got slower or faster.

[Paired traces](run-20261228T174808Z/divergence.csv) stop comparing scores at the first differing token. Subsequent differences could be explained by the changed text history. [Repeat comparisons](run-20261228T174808Z/repeat.csv) check both raw assistant content and complete reported top-five streams. The traces cannot identify an internal layer or kernel responsible for a difference.

## Scope

Two matched pairs on one shared desktop support descriptive comparisons only. Clock speeds were not locked and the model weights were not requantized. Repeated examples are not a measure of general coding ability. Nothing was published and neither prior launcher was changed.
