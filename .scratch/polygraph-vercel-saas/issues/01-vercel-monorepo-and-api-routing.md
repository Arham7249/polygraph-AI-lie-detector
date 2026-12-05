# 01: Vercel Monorepo & Python Function Wiring

**What to build:** Configure a unified Vercel deployment (`vercel.json` and Python entrypoint) so `web_ui/` (Next.js) and `polygraph_mcp/api.py` (FastAPI) deploy together on Vercel with clean `/api/*` routing and `NEXT_PUBLIC_POLYGRAPH_API_URL` support.

**Blocked by:** None (can start immediately)

**Status:** todo

- [ ] Add root `vercel.json` routing `/api/*` and `/health` to the Python FastAPI entrypoint (`polygraph_mcp/api.py`) and all frontend routes to `web_ui/`.
- [ ] Add a clean ASGI entrypoint (e.g. `api/index.py`) importing `app` from `polygraph_mcp.api` without duplicating route logic.
- [ ] Configure Vercel environment variable documentation in `.env.example` and `README.md` (`GROQ_API_KEY`, `WELLKNOWN_API_KEY`, `SANDCOVERY_API_KEY`, `POLYGRAPH_ED25519_PRIVATE_KEY`, `DATABASE_URL`).
- [ ] Verify local `uvicorn` and `next build` continue to work identically alongside `vercel.json`.

### Security Guardrails

- [ ] Never expose server environment variables (`GROQ_API_KEY`, `WELLKNOWN_API_KEY`, `SANDCOVERY_API_KEY`, `POLYGRAPH_ED25519_PRIVATE_KEY`, `DATABASE_URL`) to `NEXT_PUBLIC_*` client bundles.
- [ ] Restrict CORS `allow_origins` in `polygraph_mcp/api.py` via an explicit `ALLOWED_ORIGINS` env var in production—never combine wildcard `allow_origins=["*"]` with `allow_credentials=True`.
- [ ] Configure strict HTTP security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Content-Security-Policy`) in `vercel.json` / `next.config.mjs`.
