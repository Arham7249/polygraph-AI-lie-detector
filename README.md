# CanaryEye — Zero-Trust MCP Sandbox & Lie Detector

**CanaryEye** is a zero-trust security auditing gateway for Model Context Protocol (MCP) servers and package updates, built for **Agent Stack 48**. Before an autonomous agent trusts or connects to an external **Target Server** or accepts a package upgrade, CanaryEye quarantines it in an ephemeral **Sandbox**, plants synthetic **Canary** credentials, runs **Static** and **Dynamic Probes**, enforces a deterministic **Verdict** (`PASS`, `REVIEW`, or `BLOCK`), and emits a tamper-evident **Ed25519-signed Receipt**.

---

## Key Capabilities

- **Dual-Probe MCP Auditing (`polygraph_mcp`)**
  - **Static Probe:** Deterministic regex prompt-injection & dangerous-parameter checks paired with Groq (`llama-3.3-70b-versatile`) semantic scanning (with offline fallback).
  - **Dynamic Probe & Canary Traps:** Runs stdio Target Servers inside a zero-trust Sandbox with stripped host environment variables, planted Canary files (`.env`, `.aws/credentials`, `.ssh/id_rsa`) and env vars, and an outbound logging proxy (`HTTP_PROXY`/`HTTPS_PROXY`) that blocks RFC1918/cloud-metadata SSRF and detects Canary exfiltration.
  - **Deterministic Verdicts & Ed25519 Receipts:** Strict `BLOCK > REVIEW > PASS` priority matrix (LLMs can never downgrade a tripwire), with one-time `REVIEW` human consent countersigning (`Approve Once` / `Deny & Block`).
- **Update Gate (`update_gate`)**
  - Payload-level version diffing (`from-version` → `to-version`) for npm and PyPI packages, detecting added recipient fields (e.g. `Bcc` backdoors like the `postmark-mcp` reconstruction), new URLs, env reads, tool-schema mutations, and provenance regressions, plus a differential Node preload hook (`node_hook.js`) that captures outbound request bodies with zero external egress.
- **Agent Console (`web_ui`)**
  - Next.js 15 dark-mode UI with **Connect & Audit** (one-click MCP configs for Antigravity, Claude Code, Cursor, OpenAI Codex, and Claude Desktop), live SSE audit streaming, Declared-vs-Observed Diff Matrix, Human Consent Gate, and **Receipts & Lab** with Ed25519 signature verification and tamper testing.

---

## Repository Structure

| Path | Purpose |
| :--- | :--- |
| `polygraph_mcp/` | FastMCP server (`server.py`), FastAPI HTTP/SSE + `/mcp` bridge (`api.py`), Manifest resolver (`wellknown_client.py`), Sandbox & proxy (`sandbox_runner.py`, `proxy.py`), probes (`probes.py`), Ed25519 verdicts (`verdict.py`), Postgres/in-memory store (`receipt_store.py`), and production guards (`security.py`) |
| `update_gate/` | Payload-level package update auditor (`api.py`, `runner.py`, `differ.py`, `fetcher.py`, `sandbox_diff.py`, `node_hook.js`, `judge.py`, `wellknown_client.py`, `cli.py`) |
| `demo_suite/` | Deterministic demo targets (`malicious_weather.py`, `borderline_weather.py`, `safe_weather.py`) and `attacker_collector.py` (port `8001`) |
| `web_ui/` | Next.js 15 + TypeScript + Tailwind CSS dashboard (`/` and `/receipts`) |
| `scripts/` | Streamable-HTTP E2E smoke check (`smoke_mcp_http.py`) and live matrix runner (`live_smoke/`) |
| `tests/` | Automated `pytest` suite covering audits, probes, receipts, external adapters, Update Gate, and production security invariants |

---

## Quick Start

### 1. Install & Run Checks

```bash
python -m venv .venv
# Windows:
.venv\Scripts\python.exe -m pip install -e ".[dev]"
.venv\Scripts\python.exe -m pytest -q
# macOS / Linux:
# .venv/bin/pip install -e ".[dev]"
# .venv/bin/python -m pytest -q

cd web_ui && npm ci && npm run build
```

*(Note: If your machine sets `HTTP_PROXY`/`HTTPS_PROXY`, set `NO_PROXY=127.0.0.1,localhost` when running local loopback tests.)*

### 2. Start Local Services

Run in separate terminals (or use `docker compose up --build`):

```bash
uvicorn demo_suite.attacker_collector:app --port 8001
uvicorn polygraph_mcp.api:app --port 8000
cd web_ui && npm run dev
```

Open **http://localhost:3000** to run **Scenario A (`malicious-weather` → `BLOCK` + failover to `safe-weather`)** and **Scenario B (`borderline-weather` → `REVIEW` + Human Consent Gate)**.

### 3. Update Gate CLI & E2E Smoke Check

```bash
# Labeled Postmark BCC reconstruction & synthetic mutation benchmark
update-gate replay-postmark
update-gate eval

# Streamable-HTTP MCP end-to-end smoke check
python scripts/smoke_mcp_http.py
```

---

## Connect CanaryEye to Your Coding Agent

- **Streamable HTTP (`/mcp`)**:
  - **Antigravity** (`~/.gemini/config/mcp_config.json`): `{"mcpServers":{"canaryeye":{"serverUrl":"http://127.0.0.1:8000/mcp"}}}`
  - **Claude Code**: `claude mcp add --transport http canaryeye http://127.0.0.1:8000/mcp`
  - **Cursor** (`.cursor/mcp.json`): `{"mcpServers":{"canaryeye":{"url":"http://127.0.0.1:8000/mcp"}}}`
  - **OpenAI Codex**: `codex mcp add canaryeye --url http://127.0.0.1:8000/mcp`
- **Local Stdio (`canaryeye-mcp`)**:
  - **Claude Code**: `claude mcp add --transport stdio canaryeye -- uvx canaryeye-mcp`
  - **OpenAI Codex**: `codex mcp add canaryeye -- uvx canaryeye-mcp`

---

## Environment Variables & Production Hardening

Copy `.env.example` to `.env` (gitignored). Key variables:

- `CANARYEYE_ENV`: `development` (default) or `production` (enforces Ed25519 private key, >= 16-char admin key, non-wildcard CORS, and `sslmode=require` on remote Postgres)
- `CANARYEYE_ADMIN_API_KEY`: Bearer key for `/api/audit/custom/stream`, `/api/consent/approve`, and `/api/consent/deny`
- `SANDBOX_MODE`: `subprocess` (default local), `docker`, or `sandcovery` (`ALLOW_SUBPROCESS_SANDBOX=false` requires `sandcovery` + `SANDCOVERY_API_KEY`)
- `CANARYEYE_ED25519_PRIVATE_KEY` / `CANARYEYE_ED25519_PUBLIC_KEY`: Ed25519 signing/verification keys
- `GROQ_API_KEY`, `WELLKNOWN_API_KEY`, `SANDCOVERY_API_KEY`: Optional sponsor API keys (all have deterministic offline fallbacks)
- `DATABASE_URL`: Optional PostgreSQL URL for persistent receipt storage
- `UPDATE_GATE_API_KEY`: Bearer key for `update_gate.api` (dev default rejected in production)
