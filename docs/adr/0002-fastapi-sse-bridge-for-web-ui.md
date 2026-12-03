# FastAPI HTTP/SSE bridge for Web UI

We expose a lightweight FastAPI HTTP/SSE bridge (`polygraph_mcp/api.py`) alongside the FastMCP server (`polygraph_mcp/server.py`), sharing the same underlying audit pipeline. This lets `web_ui/` stream live step-by-step audit progress and submit human `REVIEW` consent decisions without spawning MCP stdio subprocesses from Next.js.

## Considered Options

- **Next.js spawning FastMCP over stdio**: Rejected because streaming intermediate sandbox/probe progress and handling stateful one-time consent callbacks over stateless per-request stdio spawns adds unnecessary complexity.
