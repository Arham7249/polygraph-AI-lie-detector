# 03: Live Remote Sandbox Probe Driver (Sandcovery / Vercel Sandbox)

**What to build:** Upgrade `SandboxSession.execute_remote_probe` (`polygraph_mcp/sandbox_runner.py`) to run a self-contained MCP stdio probe driver inside the remote Sandbox (performing `initialize`, `tools/list`, benign `tools/call`, Canary `.env` read detection, and outbound traffic capture) and verify it end-to-end against live Sandcovery (`SANDBOX_MODE=sandcovery`, `ALLOW_SUBPROCESS_SANDBOX=false`).

**Blocked by:** 01-vercel-monorepo-and-same-origin-routing

**Status:** todo

- [ ] Write a self-contained remote probe runner script invoked via `execute_remote_probe` inside Sandcovery that drives the Target Server's MCP stdio session and emits structured JSON telemetry (`runtime_tools`, `tool_calls`, `observed_hosts`, `failed_hosts`, `observed_files_accessed`, `canary_exfiltrated`).
- [ ] Verify `safe-weather` -> `PASS`, `borderline-weather` -> `REVIEW`, and `malicious-weather` -> `BLOCK` live under `SANDBOX_MODE=sandcovery` + `ALLOW_SUBPROCESS_SANDBOX=false` with zero host secrets passed into the sandbox.
- [ ] Verify `update_gate` differential sandbox execution also runs inside remote isolation when invoked from hosted `audit_package_update` in production.
- [ ] Add `pytest` regression coverage for the remote probe driver payload and fail-closed error handling.

### Security Guardrails

- [ ] Keep `shell=False` in `execute_remote_probe` and never pass host credentials (`DATABASE_URL`, `CANARYEYE_ADMIN_API_KEY`, `CANARYEYE_ED25519_PRIVATE_KEY`, `GROQ_API_KEY`) into any sandbox.
- [ ] Fail closed (`RuntimeError` / `REVIEW`) when `ALLOW_SUBPROCESS_SANDBOX=false` and Sandcovery is unavailable—never fall back to host `subprocess`.
- [ ] Keep `validate_declared_hosts()` SSRF filtering active before creating remote sandboxes.
