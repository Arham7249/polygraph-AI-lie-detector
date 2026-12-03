# 01: End-to-End Clean Audit Tracer Bullet

**What to build:** Establish the Python project scaffold and deliver the first complete vertical **Audit** path: resolving a **Manifest** from local fallback data, launching a clean stdio **Target Server** (`safe-weather`) inside a zero-trust `subprocess` **Sandbox**, executing the **Dynamic Probe** (`initialize`, `tools/list`, `tools/call` with benign input and 15s timeout), computing a `PASS` **Verdict**, signing the **Receipt** with Ed25519 (auto-generating an ephemeral dev keypair if unset), and exposing `audit_tool` via FastMCP.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Project packaging and environment template are configured at the repo root.
- [ ] Local **Manifest** fallback resolver returns declared metadata for `safe-weather`, `malicious-weather`, and `borderline-weather`.
- [ ] `subprocess` **Sandbox** strips host environment variables, uses an ephemeral temp directory, and cleans up in a `finally` block with `destroyed: true` and lifecycle timestamps.
- [ ] `safe-weather` **Target Server** responds to `get_weather` with a mock forecast and zero side effects.
- [ ] **Dynamic Probe** runs `initialize`, `tools/list`, and `tools/call` against `safe-weather` inside the **Sandbox**.
- [ ] **Verdict** engine emits `PASS` with `requires_consent: false` and an Ed25519-signed **Receipt** that passes signature verification and fails verification if tampered.
- [ ] FastMCP server exposes `audit_tool(tool_id, force_fresh=False)`.
- [ ] Automated end-to-end test verifies `audit_tool("safe-weather")` returns a valid, verifiable `PASS` **Receipt**.
