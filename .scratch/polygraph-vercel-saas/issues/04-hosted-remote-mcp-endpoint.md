# 04: Hosted Remote MCP Endpoint (Streamable HTTP / SSE)

**What to build:** Expose `audit_tool` over a public, open-source hosted remote MCP transport (Streamable HTTP / SSE) on Vercel and update `AgentConfigGenerator.tsx` so any user can connect **Antigravity**, **Claude Desktop**, or **Cursor** to Polygraph via URL without cloning the repo.

**Blocked by:** 02: Persistent Postgres Storage for Receipts & Collector State, 03: Production Remote Sandboxing (Sandcovery / Vercel Sandbox)

**Status:** todo

- [ ] Expose FastMCP's remote Streamable HTTP / SSE endpoint under `/api/mcp` for public open-source `audit_tool` calls.
- [ ] Add IP-based rate limiting and concurrency caps on `/api/mcp` and `/api/audit/*` to protect shared `GROQ_API_KEY` and `SANDCOVERY_API_KEY` quotas without requiring user sign-in.
- [ ] Update `web_ui/src/components/AgentConfigGenerator.tsx` to offer both **Hosted URL** (`/api/mcp`) and **Local Stdio** config tabs.
- [ ] Verify end-to-end connection from a real MCP client to the deployed Vercel `/api/mcp` endpoint calling `audit_tool`.

### Security Guardrails

- [ ] Enforce strict input validation on `tool_id` / JSON-RPC payloads and IP-based rate limiting (`429`) on `/api/mcp` so a single client cannot exhaust worker or sandbox capacity.
- [ ] Never pass host secrets (`GROQ_API_KEY`, `SANDCOVERY_API_KEY`, `DATABASE_URL`, `POLYGRAPH_ED25519_PRIVATE_KEY`) into any audited Target Server **Sandbox**.
