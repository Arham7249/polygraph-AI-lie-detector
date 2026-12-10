# CanaryEye — Zero-Trust MCP Sandbox & Lie Detector

**CanaryEye** is an MCP (Model Context Protocol) security auditing server built for **Agent Stack 48**. Before an autonomous agent trusts or connects to an external **Target Server** or package update, CanaryEye quarantines it in an ephemeral **Sandbox**, plants synthetic **Canary** credentials, runs **Static Probe** and **Dynamic Probe** checks, enforces a deterministic **Verdict** (`PASS`, `REVIEW`, or `BLOCK`), and emits an Ed25519-signed **Receipt**.

## Architecture

- `polygraph_mcp/` — FastMCP server (`server.py` exposing `audit_tool`, `audit_custom_server`, `audit_package_update` over `stdio` and `streamable-http`), FastAPI HTTP/SSE + `/mcp` bridge (`api.py`), shared `receipt_store.py`, production `security.py`, **Manifest** resolver (`wellknown_client.py`), **Sandbox** & outbound logging proxy (`sandbox_runner.py`, `proxy.py`), probes (`probes.py`), and deterministic **Verdict** + Ed25519 signer (`verdict.py`).
- `update_gate/` — Payload-level MCP package update diff & differential Node sandbox (`ALLOW` / `REVIEW` / `BLOCK`).
- `demo_suite/` — Auditable MCP targets (`malicious_weather.py`, `borderline_weather.py`, `safe_weather.py`) and `attacker_collector.py` (port `8001`).
- `web_ui/` — Next.js + Tailwind console (`Connect & Audit` with ready-to-paste configs for **Antigravity**, **Claude Code**, **Cursor**, **OpenAI Codex**, and **Claude Desktop**, plus `Receipts & Lab` with live Receipt sync and Ed25519 tamper detection).
- `tests/` — Offline `pytest` suite.

## Connect CanaryEye to Your Coding Agent

Start the backend (`uvicorn polygraph_mcp.api:app --port 8000`) and frontend (`cd web_ui && npm run dev`), open `http://localhost:3000`, and copy the configuration directly from **Connect & Audit**:

- **Remote MCP (`Streamable HTTP` at `/mcp`)** — zero local clone:
  - **Antigravity** (`~/.gemini/config/mcp_config.json`): `{"mcpServers":{"canaryeye":{"serverUrl":"http://127.0.0.1:8000/mcp"}}}`
  - **Claude Code**: `claude mcp add --transport http canaryeye http://127.0.0.1:8000/mcp`
  - **Cursor** (`.cursor/mcp.json`): `{"mcpServers":{"canaryeye":{"url":"http://127.0.0.1:8000/mcp"}}}`
  - **OpenAI Codex**: `codex mcp add canaryeye --url http://127.0.0.1:8000/mcp`
- **Local Stdio (`canaryeye-mcp`)** — zero-clone CLI (`uvx canaryeye-mcp`, or `python -m polygraph_mcp.server` from a local checkout):
  - **Claude Code**: `claude mcp add --transport stdio canaryeye -- uvx canaryeye-mcp`
  - **OpenAI Codex**: `codex mcp add canaryeye -- uvx canaryeye-mcp`

Any audit executed over `/mcp` automatically syncs to the **Receipts & Lab** tab in the Web UI (`GET /api/receipts`), where you can verify its Ed25519 signature against `GET /api/public-key`.

## Environment Variables

Copy `.env.example` to `.env`:

- `CANARYEYE_ENV`: `development` (default) or `production` (requires `CANARYEYE_ED25519_PRIVATE_KEY` + `CANARYEYE_ADMIN_API_KEY` and disables wildcard CORS)
- `CANARYEYE_ADMIN_API_KEY`: Operator bearer key protecting `POST /api/audit/custom/stream`, `POST /api/consent/approve`, and `POST /api/consent/deny`
- `SANDBOX_MODE`: `subprocess` (default local), `docker`, or `sandcovery`
- `ALLOW_SUBPROCESS_SANDBOX`: set to `false` in multi-tenant production to require `SANDBOX_MODE=sandcovery` + `SANDCOVERY_API_KEY`
- `ALLOWED_ORIGINS` / `CANARYEYE_MCP_ALLOWED_HOSTS`: comma-separated public frontend origins and `/mcp` Host allowlist
- `CANARYEYE_RATE_LIMIT_RPM`: per-IP sliding-window limit on `/mcp` and `/api/audit/*` (default `60`)
- `DATABASE_URL`: optional PostgreSQL connection string (`sslmode=require` enforced in production)
- `WELLKNOWN_API_KEY` / `WELLKNOWN_API_URL`: optional Wellknown **Manifest** API credentials (falls back to `polygraph_mcp/manifests_fallback.json`)
- `SANDCOVERY_API_KEY` / `SANDCOVERY_API_URL`: optional Sandcovery **Sandbox** API credentials
- `GROQ_API_KEY`: optional Groq key for `llama-3.3-70b-versatile` **Static Probe** semantic scan (falls back to deterministic heuristics)
- `CANARYEYE_ED25519_PRIVATE_KEY` / `CANARYEYE_ED25519_PUBLIC_KEY`: Ed25519 signing/verification keys (legacy `POLYGRAPH_*` names also accepted)

## Quick Start & Checks

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
cd web_ui && npm ci && npm run build
```

Run the Streamable HTTP end-to-end smoke check (starts an ephemeral server automatically or accepts `--base-url`):

```bash
python scripts/smoke_mcp_http.py
```

Run locally with two terminals (`polygraph_mcp.api` + `web_ui`):

```bash
uvicorn polygraph_mcp.api:app --port 8000
cd web_ui && npm run dev
```

Or run with Docker Compose:

```bash
docker compose up --build
```

---

## Update Gate (Payload-Level Version Diff & Differential Sandbox)

`update_gate/` implements payload-level MCP update verification (`ALLOW` / `REVIEW` / `BLOCK` with line-level evidence) via FastAPI + CLI (`update-gate`), and is also exposed to connected agents via `audit_package_update` on the CanaryEye MCP server:

- **API**: `uvicorn update_gate.api:app --port 8010` (`POST /v1/audits`, `GET /v1/audits/{id}`, `GET /v1/audits/{id}/diff`, `POST /v1/pins`, bearer auth via `UPDATE_GATE_API_KEY`).
- **CLI**: `update-gate replay-postmark`, `update-gate eval`, or `update-gate audit --ecosystem npm --package <pkg> --from-version <v1> --to-version <v2>`.
