# 03: Production Remote Sandboxing (Sandcovery / Vercel Sandbox)

**What to build:** Enforce remote **Sandbox** isolation (`SANDBOX_MODE=sandcovery`) in production SaaS deployments so untrusted user-submitted MCP servers never execute in `subprocess` mode on the Vercel serverless host.

**Blocked by:** 01: Vercel Monorepo & Python Function Wiring

**Status:** todo

- [ ] Add a production guard (`POLYGRAPH_ENV=production` or `ALLOW_SUBPROCESS_SANDBOX=false`) that rejects `subprocess` fallback and requires `SANDBOX_MODE=sandcovery` with a valid `SANDCOVERY_API_KEY`.
- [ ] `[Requires Sandcovery docs]` Complete live end-to-end verification of `create_sandcovery_sandbox` and `execute_remote_probe` against the hosted Sandcovery API (`POST /sandboxes`, `/exec`, `DELETE`).
- [ ] Ensure `POST /api/audit/custom/stream` enforces strict timeouts (`ttl_seconds=60`) and cleans up remote sandboxes in `finally`.

### Security Guardrails

- [ ] Fail closed (`503` or `REVIEW`/`BLOCK`) if `SANDBOX_MODE=sandcovery` is required in production and `SANDCOVERY_API_KEY` is missing or unreachable—never silently fall back to local `subprocess` on a multi-tenant server.
- [ ] Never pass host `DATABASE_URL`, auth secrets, or `POLYGRAPH_ED25519_PRIVATE_KEY` into any remote sandbox environment.
- [ ] Reject private RFC1918, loopback, and cloud metadata (`169.254.169.254`) entries in user-supplied `declared_hosts` to prevent SSRF via allowlist bypass.
