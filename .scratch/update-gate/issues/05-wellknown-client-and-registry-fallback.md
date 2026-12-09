# 05: Wellknown Streamable-HTTP Client, MCP Registry Fallback & Remote Snapshots

**What to build:** Integrate the Wellknown streamable-HTTP client (`https://wellknown.network/mcp`: `search_agents`, `get_agent`, `check_status`, `resolve_agent` with optional `WELLKNOWN_API_KEY`), add fallback to the MCP Registry (`GET /v0/servers`) when Wellknown records lack package links, and support declared-versus-observed snapshot diffing for remote servers.

**Blocked by:** 01: Core Audit API, Bearer Auth & Version Diff Tracer Bullet

**Status:** done

- [x] Wellknown client invokes `search_agents`, `get_agent`, `check_status`, and `resolve_agent` against `https://wellknown.network/mcp` over streamable HTTP.
- [x] When Wellknown records do not link to npm/PyPI packages, resolver falls back to MCP Registry `GET /v0/servers`.
- [x] Remote server snapshot store records Wellknown declared-versus-observed state and diffs against the previous snapshot.
- [x] Contract tests verify Wellknown tool calls, MCP Registry fallback, and remote snapshot diffing.
