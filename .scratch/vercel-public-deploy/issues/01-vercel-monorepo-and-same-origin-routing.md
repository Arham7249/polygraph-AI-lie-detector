# 01: Vercel Monorepo Config, Python ASGI Entrypoint & Same-Origin UI Routing

**What to build:** Add root Vercel deployment configuration (`vercel.json` and `api/index.py` exporting the FastAPI `app` from `polygraph_mcp.api`) and update `web_ui/` API/MCP URL resolution so the Next.js frontend and Python `/api/*` + `/mcp` + `/health` backend run seamlessly under one Vercel deployment (as well as split hosting via `NEXT_PUBLIC_CANARYEYE_API_URL`).

**Blocked by:** None (can start immediately)

**Status:** todo

- [ ] Add `api/index.py` importing `app` from `polygraph_mcp.api` without duplicating routes or middleware.
- [ ] Add root `vercel.json` routing `/mcp`, `/api/*`, and `/health` to `api/index.py` and frontend traffic to `web_ui/` (with `CANARYEYE_MCP_STATELESS=true` documented for serverless invocations).
- [ ] Ensure Vercel Python dependencies (`requirements.txt` or `pyproject.toml` build configuration) include `polygraph_mcp`, `update_gate`, and `demo_suite` runtime packages cleanly.
- [ ] Update `web_ui/src/app/page.tsx` and `AgentConfigGenerator.tsx` so when `NEXT_PUBLIC_CANARYEYE_API_URL` is unset in a unified Vercel deploy, browser fetches use same-origin (`""`) and `AgentConfigGenerator` displays `${window.location.origin}/mcp` instead of `http://127.0.0.1:8000/mcp`.
- [ ] Verify local `uvicorn polygraph_mcp.api:app` and `cd web_ui && npm run build` continue passing with zero regressions.

### Security Guardrails

- [ ] Preserve `enable_dns_rebinding_protection=True` on `/mcp` and pass Vercel hostnames via `CANARYEYE_MCP_ALLOWED_HOSTS` (never disable DNS rebinding checks).
- [ ] Keep `ALLOWED_ORIGINS` strict in `CANARYEYE_ENV=production`—never combine `allow_origins=["*"]` with `allow_credentials=True`.
- [ ] Never expose server secrets (`CANARYEYE_ADMIN_API_KEY`, `CANARYEYE_ED25519_PRIVATE_KEY`, `DATABASE_URL`, `GROQ_API_KEY`, `SANDCOVERY_API_KEY`, `WELLKNOWN_API_KEY`) via `NEXT_PUBLIC_*`.
- [ ] Preserve CSP and security headers in `web_ui/next.config.mjs` and `polygraph_mcp/api.py`, and keep `tests/test_security_invariants_guard.py` green.
