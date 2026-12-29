# Selected publisher data

[Unsloth Dynamic 3.5](https://unsloth.ai/docs/basics/dynamic-3.0-ggufs/unsloth-dynamic-3.5-ggufs.md) accessed December 28, 2026. Scores transcribed for comparison in README.md.

| Quant              |   GB | Recovery | TB 4.1 | TB 2.1, interleaved on (512K context) | TB 2.1, interleaved off (512K context) | DeepSWE (512K context) | LCB v6 (128K context) | Aider (256K context) | KLD (32K context) |
| ------------------ | ---: | -------: | -----: | ------------------------------------: | -------------------------------------: | ---------------------: | --------------------: | -------------------: | ----------------: |
| **Official FP8**   |    - |  100.00% |  22.58 |                                 84.71 |                                  83.53 |                  65.49 |                 72.57 |                69.71 |                 - |
| Un3.5 UD-IQ2\_XS   | 12.5 |   93.35% |  17.74 |                                 79.61 |                                  79.22 |                  58.85 |                 72.76 |                65.14 |            0.0547 |
| Un3.5 UD-Q3\_K\_XL | 18.9 |   96.15% |  16.67 |                                 82.53 |                                  80.01 |                  64.60 |                 72.00 |                67.14 |            0.0158 |
| Un3.5 UD-Q4\_K\_XL | 24.5 |   97.08% |  19.11 |                                 82.91 |                                  80.52 |                  64.52 |                 72.52 |                66.81 |            0.0096 |
