# 05: Vercel Production Env Provisioning & Live Public E2E Verification

**What to build:** Provision all required production environment variables on Vercel, deploy to your public Vercel domain, and verify end-to-end with `scripts/smoke_mcp_http.py` plus live coding agents (**Antigravity**, **Claude Code**, **Cursor**, **OpenAI Codex**).

**Blocked by:** 01-vercel-monorepo-and-same-origin-routing, 02-postgres-driver-and-live-receipt-persistence, 03-live-remote-sandbox-probe-driver

**Status:** todo

- [ ] Configure Vercel environment variables (Server-side only, never `NEXT_PUBLIC_*`):
  - `CANARYEYE_ENV=production`
  - `ALLOW_SUBPROCESS_SANDBOX=false`
  - `SANDBOX_MODE=sandcovery` + `SANDCOVERY_API_KEY`
  - `CANARYEYE_ED25519_PRIVATE_KEY` (generated persistent key) + `CANARYEYE_PUBLIC_KEY_ID`
  - `CANARYEYE_ADMIN_API_KEY` (>= 16 chars)
  - `DATABASE_URL` (Postgres with `sslmode=require`)
  - `ALLOWED_ORIGINS=https://<your-vercel-domain>`
  - `CANARYEYE_MCP_ALLOWED_HOSTS=<your-vercel-domain>`
  - `CANARYEYE_MCP_STATELESS=true`
  - `CANARYEYE_TRUST_PROXY=true`
  - `CANARYEYE_RATE_LIMIT_RPM=60`
  - Optional: `GROQ_API_KEY`, `WELLKNOWN_API_KEY`
- [ ] Run `python scripts/smoke_mcp_http.py --base-url https://<your-vercel-domain>` and confirm `status: ok` (`malicious-weather` -> `BLOCK`, `safe-weather` -> `PASS`, Ed25519 verified, `/api/receipts` synced).
- [ ] Connect **Antigravity** (and optionally **Claude Code** / **Cursor** / **Codex**) using the snippet copied directly from the live Vercel frontend and verify a real audit appears in **Receipts & Lab**.
- [ ] Confirm `429` rate limiting, `401` unauthenticated consent protection, security headers (`CSP`, `X-Frame-Options`, `nosniff`), and DNS-rebinding `Host` rejection on the live deployment.

### Security Guardrails

- [ ] Store all secrets strictly in Vercel Server Environment Variables (marked sensitive, never `NEXT_PUBLIC_*`).
- [ ] Verify live `429` rate limiting on `/mcp` + `/api/audit/*`, `401` on unauthenticated `/api/consent/*` + `/api/audit/custom/stream`, and `421` DNS-rebinding rejection for untrusted `Host` headers.
- [ ] Keep `tests/test_production_hardening.py` and `tests/test_security_invariants_guard.py` passing before and after deploy.
