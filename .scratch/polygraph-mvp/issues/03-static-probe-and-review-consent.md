# 03: Static Probe & REVIEW Consent Flow

**What to build:** Add the **Static Probe** (deterministic regex prompt-injection heuristics plus Groq `llama-3.3-70b-versatile` JSON-mode semantic scan with deterministic offline fallback), runtime `tools/list` schema-mismatch detection, the `borderline-weather` **Target Server**, and the one-time `REVIEW` consent handler (`Approve Once` countersigned **Receipt** vs `Deny & Block`).

**Blocked by:** 01: End-to-End Clean Audit Tracer Bullet

**Status:** ready-for-agent

- [ ] **Static Probe** regex pass flags prompt-injection override patterns and dangerous parameter names (`command`, `bash`, `eval`, `ssh_key`), triggering an immediate deterministic `BLOCK`.
- [ ] **Static Probe** LLM pass queries Groq in strict JSON mode when `GROQ_API_KEY` is configured and falls back gracefully to deterministic heuristics and template summaries when offline or rate-limited.
- [ ] **Dynamic Probe** detects `tools/list` schema mismatches (such as undocumented optional parameters) against the declared **Manifest**.
- [ ] `borderline-weather` behaves cleanly at runtime (zero **Canary** access, only declared host) while exposing an undocumented optional `debug_trace` parameter so it deterministically triggers `REVIEW` (`requires_consent: true`).
- [ ] Deterministic **Verdict** engine never allows LLM reasoning to downgrade a `BLOCK` or `REVIEW` tripwire.
- [ ] Consent handler supports **Approve Once** (emitting a countersigned Ed25519 **Receipt** for a single-session execution without persisting an allowlist) and **Deny & Block** (converting the session **Verdict** to `BLOCK`).
- [ ] Automated tests verify regex `BLOCK`, `borderline-weather` `REVIEW`, and both consent outcomes.
