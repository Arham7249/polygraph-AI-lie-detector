# CanaryEye Public Vercel Deployment Specification

Status: todo

## Problem Statement

CanaryEye's core MCP server (`/mcp` Streamable HTTP), security hardening, and Next.js Web UI (`web_ui/`) are verified locally, but deploying CanaryEye publicly on Vercel so anyone can use it requires:
1. Unified Vercel monorepo routing (`vercel.json` + Python ASGI entrypoint + same-origin frontend defaults) with `CANARYEYE_MCP_STATELESS=true`.
2. Adding `psycopg[binary]` so `receipt_store.py` persists Ed25519 Receipts in managed Postgres (`DATABASE_URL`) across serverless cold starts.
3. Live remote sandbox verification (`Sandcovery` or Vercel Sandbox) with a real JSON-RPC probe driver so `ALLOW_SUBPROCESS_SANDBOX=false` works end-to-end without host subprocess execution.
4. Publishing `canaryeye-mcp` (PyPI / verified `uvx`) for users who also audit private local servers.
5. Configuring Vercel production environment variables and verifying the live URL with `scripts/smoke_mcp_http.py` and real coding agents (Antigravity, Claude Code, Cursor, Codex).

## Related Backlog

- Supersedes the older pre-rename draft notes in `.scratch/polygraph-vercel-saas/`.
