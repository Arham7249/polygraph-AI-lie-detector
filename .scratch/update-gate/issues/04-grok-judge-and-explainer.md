# 04: xAI Grok Judge & Explainer (No-Downgrade Enforcement)

**What to build:** Integrate xAI Grok (`XAI_API_KEY`, `https://api.x.ai`) as the structured judge and explainer: send only structured findings (treating code as data, never exposing API keys), parse strict JSON responses, and enforce the invariant that Grok can escalate or explain findings but can never downgrade a deterministic `BLOCK` or `REVIEW` verdict.

**Blocked by:** 01: Core Audit API, Bearer Auth & Version Diff Tracer Bullet

**Status:** ready-for-agent

- [ ] Grok judge client calls `https://api.x.ai` in strict JSON mode when `XAI_API_KEY` is set, and falls back deterministically when unset or unavailable.
- [ ] Prompting treats audited code/findings strictly as data and never passes server-side secrets.
- [ ] Verdict combiner enforces `final_verdict = max(deterministic_verdict, grok_verdict)` so Grok can escalate (`ALLOW -> REVIEW -> BLOCK`) but never downgrade.
- [ ] Tests verify Grok JSON parsing, escalation, offline fallback, and no-downgrade enforcement even when Grok returns `ALLOW`.
