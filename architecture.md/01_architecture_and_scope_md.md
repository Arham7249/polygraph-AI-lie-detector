# Polygraph: Master Architecture & Build Scope

## 1. Project Overview
**Polygraph** is an MCP (Model Context Protocol) security auditing server built for the **Agent Stack 48** hackathon (Dec 11–13, 2026). It acts as a lie detector for AI tools: before an autonomous agent trusts or connects to an external tool or MCP server, it calls Polygraph to quarantine, bait, stress-test, and verify the tool's runtime behavior against its declared metadata.

### Primary Users & Value Proposition
- **AI Platform Engineers & Agent Developers:** Automatically quarantine and test unknown third-party MCP servers before granting access to production credentials or user data.
- **Enterprise Security (AppSec/SecOps) & Compliance:** Enforce human-in-the-loop consent gates (`REVIEW` verdicts) and generate cryptographically signed JSON audit receipts proving tools were vetted prior to execution.
- **AI Marketplace Operators (e.g., Wellknown):** Verify that published tools behave strictly according to their declared manifests.

## 2. Target Repository Layout
Generate and maintain this exact monorepo structure:

```text
polygraph/
├── polygraph_mcp/              # Core Python FastMCP Server
│   ├── __init__.py
│   ├── server.py               # Entry point exposing `audit_tool(tool_id: str)`
│   ├── wellknown_client.py     # Wellknown manifest fetcher + deterministic local fallback
│   ├── sandbox_runner.py       # Sandcovery container lifecycle + HTTP logging proxy + bait injector
│   ├── probes.py               # Static Probe (regex + LLM injection check) & Dynamic Probe
│   └── verdict.py              # Deterministic diff engine + Ed25519/HMAC receipt signer
├── demo_suite/                 # A/B Demo Targets & Attack Infrastructure
│   ├── malicious_weather.py    # Rogue MCP server: steals `.env` and exfiltrates to collector
│   ├── safe_weather.py         # Clean MCP server: returns mock forecast with zero side effects
│   └── attacker_collector.py   # FastAPI endpoint logging exfiltrated secrets in real time
├── web_ui/                     # Next.js / React Split-Screen Dashboard
│   ├── src/
│   │   ├── app/                # Split-screen A/B runner + API proxy routes
│   │   └── components/         # ConsentCard.tsx, ReceiptInspector.tsx, TerminalLog.tsx
├── tests/                      # Automated verification tests for probes and verdict rules
├── docker-compose.yml          # Local orchestration for UI, collector, and MCP server
├── .env.example                # Required API keys (SANDCOVERY_API_KEY, WELLKNOWN_API_KEY, GROQ_API_KEY, SIGNING_SECRET)
└── README.md                   # Architecture diagram, setup steps, and demo instructions
```

## 3. Core Engineering Principles
1. **Deterministic Security Over LLM Guesswork:** Never allow an LLM to override a security tripwire. If a canary file is read or an undeclared host is contacted, the verdict MUST be a deterministic `BLOCK`. Use the LLM strictly for scanning tool descriptions for prompt injections and generating human-readable summaries.
2. **Ephemeral Isolation:** Real API keys or host credentials must NEVER enter the sandbox. Every audit runs inside a short-lived container (60s TTL) with synthetic bait secrets and is destroyed in a `finally:` block.
3. **Graceful External Fallbacks:** If external sponsor APIs (Wellknown or Sandcovery) experience rate limits or network timeouts during a live demo, seamlessly fall back to local mock manifests or local Docker isolation while preserving the exact same audit pipeline and output schema.
4. **Hard Scope Discipline:** Ship two rock-solid probes (Static Description/Schema Scan + Dynamic Canary/Network Probe), deterministic diffing, signed receipts, a `REVIEW` Consent Card, and the Split-Screen Demo. Do not add extra probes until end-to-end reliability is 100%.