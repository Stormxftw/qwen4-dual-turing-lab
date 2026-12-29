# Private draft for a future social post

Can quantization-aware expert placement improve heterogeneous CPU/GPU inference for dynamically quantized mixture-of-experts models on memory-constrained consumer hardware?

We started with two 8 GB Turing GPUs, a 32 GB Windows PC and one Qwen4 quant. What happens if we keep the weights fixed and change which experts run on the CPU?

## Editorial notes

Keep the question open. The stock and tuned launchers differ in placement and working-set management. Link the protocol and negative results before making a claim about the mechanism. No publication scheduled.

## Private evidence note, Q4T-002

Across five JavaScript prompts on this PC, our tuned configuration averaged 43.07 tokens/s versus 37.70 stock. Each configuration reproduced its own responses. None of the five full answers matched across configurations. The old scheduling prompt matched every time. This is why we expanded the test.

The two configurations changed placement and working-set management together. Keep the causal question open. [Study and limitations](Q4T-002/REPORT.md)

## Private evidence note, Q4T-003

With 12 CPU expert blocks in both configurations, moving nine of them later raised throughput on an identical 192-token continuation from 28.04 to 31.94 tokens/s. The direction repeated in both launch pairs. On one unconstrained coding task the answers matched through token 64 and split on token 65. Both implementations passed. GPU clocks and weight sizes differed, so the cause remains an open question. [Experiment and limitations](Q4T-003/REPORT.md)

## Private evidence note, Q4T-004

We moved four CPU expert blocks at a time and replayed the same 192 tokens. The largest gain came when we crossed from IQ3_S to IQ4_XS gate and up projections, +6.67% in forward order and +7.91% in reverse. The largest same-format shift was 3.42%. Both GPUs also clocked higher across the boundary, and host expert weights grew by 208 MiB. The pattern replicated on one machine. The cause is still open. [Data and limitations](Q4T-004/REPORT.md)

## Private evidence note, Q4T-005

On the i7-9700K, the larger IQ4_XS routed projections finished in 168 µs versus 269 µs for IQ3_S at six threads, rotating through all 256 experts eight at a time. That is 37.5% lower CPU latency for the sampled tensors. With repeated IDs, the difference grew. The operations used different real weights and the same synthetic input. This does not establish a 37.5% end-to-end speedup. [Methods, results and limitations](Q4T-005/REPORT.md)

## Private evidence note, Q4T-006

We encoded the same four Qwen4 expert projections both ways. On an i7-9700K with six threads and rotating routes, IQ4_XS took 206 µs versus 345 µs for IQ3_S despite using 23.6% more space. The two launches showed 31.4% and 46.3% lower latency. Both used uniform importance weights and one synthetic input. The larger format also tracked BF16 more closely on that input. This is a CPU projection result. Full-model generation and task quality remain open. [Matched comparison](Q4T-006/REPORT.md)

## Private evidence note, Q4T-007

We recorded the activations and expert choices of Qwen4 on a fixed 192-token coding continuation. All 768 original CPU projections replayed byte for byte. When we encoded the same BF16 weights both ways and replayed that trace on six i7-9700K threads, IQ4_XS took 133 µs per projection versus 277 µs for IQ3_S. It used 23.6% more space per tensor and tracked the BF16 projection more closely. One trace, four tensors, uniform importance weights. The 2.08× ratio applies to those CPU projections only. [Methods and raw evidence](Q4T-007/REPORT.md)
