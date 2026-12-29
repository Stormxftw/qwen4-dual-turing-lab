# Supervised build protocol

One complete application, blank start. Local Qwen4 UD-Q3_K_XL Turing, 4096 context, no other generative model supplies app code. Supervisor owns the task, operating tools, diagnostics and assessment. Accept only allowlisted text paths. Snapshot every response, generated revision, tool result and exact prompt. One action per call, compact working context. Maximum 26 turns per attempt. Allow feedback and repair, report any supervisor hints. Separate the first submitted result and any intervention. No network, host mounts or arbitrary host commands for untrusted code. Use only synthetic records.

Completion requires a submitted runnable static app with the client workflow verified including reload, independent examples, a mobile check, and review of screenshots and code before local handoff. No aggregate capability claim from a single app.
