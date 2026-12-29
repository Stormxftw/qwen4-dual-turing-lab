# Q4T-001 experimental launcher

Use [Start-Qwen4-Turing.cmd](../Start-Qwen4-Turing.cmd) on the tested PC with other model servers stopped. Wait for **TUNED READY** after the server's loading messages. Connect to http://127.0.0.1:18988/v1 with model qwen4-35b-a3b-ud-q3-k-xl. Press Ctrl+C to stop. This launcher shares the stock port and model files.

The placement is fixed for the RTX 2070 SUPER followed by the RTX 2080 in PCI order. It has less tolerance for other GPU users than auto-fit. If memory is tight or loading fails, close this process and run [Start-Qwen4.cmd](../Start-Qwen4.cmd). The stock launcher remains unchanged. Both launchers need sufficient host RAM and commit at startup.

The tuned launcher uses the measured E configuration. Windows is asked once to remove pages from this child process's resident working set after load. Needed pages return on access. The sustained gain was measured only on the repeated scheduling task. See the [report](REPORT.md) for the failed replication and test limits.
