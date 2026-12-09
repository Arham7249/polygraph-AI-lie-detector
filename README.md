# Polygraph — AI Tool Lie Detector

**Polygraph** is an MCP (Model Context Protocol) security auditing server built for **Agent Stack 48**. Before an autonomous agent trusts or connects to an external **Target Server**, Polygraph quarantines it in an ephemeral **Sandbox**, plants synthetic **Canary** credentials, runs **Static Probe** and **Dynamic Probe** checks, enforces a deterministic **Verdict** (`PASS`, `REVIEW`, or `BLOCK`), and emits an Ed25519-signed **Receipt**.

## Architecture

- `polygraph_mcp/` — Core FastMCP server (`server.py` exposing `audit_tool`), FastAPI HTTP/SSE bridge (`api.py`), **Manifest** resolver (`wellknown_client.py`), **Sandbox** & outbound logging proxy (`sandbox_runner.py`), probes (`probes.py`), and deterministic **Verdict** + Ed25519 signer (`verdict.py`).
- `demo_suite/` — Local A/B demo targets (`malicious_weather.py`, `borderline_weather.py`, `safe_weather.py`) and `attacker_collector.py` (port `8001`).
- `web_ui/` — Next.js + Tailwind dark-mode split-screen dashboard comparing an Unprotected Agent vs. a Polygraph-Protected Agent.
- `tests/` — Offline `pytest` suite covering clean `PASS`, malicious `BLOCK`, static regex + Groq JSON mode, `REVIEW` one-time consent, external adapters, and the SSE bridge.

## Environment Variables

Copy `.env.example` to `.env` and fill in optional keys:

- `SANDBOX_MODE`: `subprocess` (default local), `docker`, or `sandcovery`
- `WELLKNOWN_API_KEY` / `WELLKNOWN_API_URL`: Optional Wellknown **Manifest** API credentials (falls back to `polygraph_mcp/manifests_fallback.json`)
- `SANDCOVERY_API_KEY` / `SANDCOVERY_API_URL`: Optional Sandcovery **Sandbox** API credentials
- `GROQ_API_KEY`: Optional Groq key for `llama-3.3-70b-versatile` **Static Probe** semantic scan (falls back to deterministic heuristics)
- `POLYGRAPH_ED25519_PRIVATE_KEY`: Optional Ed25519 private key (auto-generates an ephemeral dev keypair if unset)
- `POLYGRAPH_ED25519_PUBLIC_KEY`: Optional Ed25519 public key (hex or PEM) that **Receipt** verification is pinned to. Set it on any verifier that did not sign the **Receipt** itself — including a client of the stdio MCP server, and any host restarting with a new ephemeral key. With neither key configured, a verifier trusts only Receipts signed in its own process.

## Quick Start (Local Dev)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest -v
```

Run the 3 local services in separate terminals:

```bash
uvicorn demo_suite.attacker_collector:app --port 8001
uvicorn polygraph_mcp.api:app --port 8000
cd web_ui && npm install && npm run dev
```

Or run everything with Docker Compose:

```bash
docker compose up --build
```

Open `http://localhost:3000`:
- **Scenario A (`malicious-weather`)**: Left panel leaks `.env` secrets to `:8001`; right panel issues `BLOCK`, verifies the Ed25519 **Receipt**, and fails over to `safe-weather` with `EXFILTRATED SECRETS: 0`.
- **Scenario B (`borderline-weather`)**: Triggers `REVIEW` on an undocumented optional parameter and opens the Human Consent Card (`Approve Once` vs `Deny & Block`).

---

## Update Gate (Payload-Level Version Diff & Differential Sandbox)

`update_gate/` implements payload-level MCP update verification (`ALLOW` / `REVIEW` / `BLOCK` with line-level evidence) via FastAPI + CLI:

- **API**: `uvicorn update_gate.api:app --port 8010` (`POST /v1/audits`, `GET /v1/audits/{id}`, `GET /v1/audits/{id}/diff`, `POST /v1/pins`, bearer auth via `UPDATE_GATE_API_KEY`).
- **CLI**: `update-gate replay-postmark`, `update-gate eval`, or `update-gate audit --ecosystem npm --package <pkg> --from-version <v1> --to-version <v2>`.
- **Environment variables**: `WELLKNOWN_API_KEY`, `SANDCOVERY_API_KEY`, `GROQ_API_KEY`, `UPDATE_GATE_API_KEY` (kept in gitignored `.env`).
- **Postmark Replay**: `postmark-mcp-replay` is a clearly labeled reconstruction based on Snyk and Koi write-ups of the removed `postmark-mcp` package, paired with three labeled synthetic mutations (`synthetic-new-url`, `synthetic-env-read`, `synthetic-injected-description`).
