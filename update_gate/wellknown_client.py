from __future__ import annotations

import json
import os
from typing import Any

import httpx

_WELLKNOWN_MCP_URL = "https://wellknown.network/mcp"
_MCP_REGISTRY_URL = "https://registry.modelcontextprotocol.io/v0/servers"
_REMOTE_SNAPSHOTS: dict[str, dict[str, Any]] = {}


async def call_wellknown_tool(
    tool_name: str,
    arguments: dict[str, Any],
    http_client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    """Call a tool on https://wellknown.network/mcp over streamable HTTP."""
    url = os.environ.get("WELLKNOWN_MCP_URL", _WELLKNOWN_MCP_URL).strip()
    api_key = os.environ.get("WELLKNOWN_API_KEY", "").strip()
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    rpc_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
    }
    if http_client is not None:
        resp = await http_client.post(url, json=rpc_payload, headers=headers, timeout=10.0)
    else:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json=rpc_payload, headers=headers)
    resp.raise_for_status()
    ctype = resp.headers.get("content-type", "")
    if "text/event-stream" in ctype:
        for line in resp.text.splitlines():
            if line.startswith("data: "):
                return json.loads(line[6:]).get("result", {})
        return {}
    return resp.json().get("result", {})


async def search_agents(query: str, http_client: httpx.AsyncClient | None = None) -> dict[str, Any]:
    return await call_wellknown_tool("search_agents", {"query": query}, http_client=http_client)


async def get_agent(agent_id: str, http_client: httpx.AsyncClient | None = None) -> dict[str, Any]:
    return await call_wellknown_tool("get_agent", {"id": agent_id}, http_client=http_client)


async def check_status(agent_id: str, http_client: httpx.AsyncClient | None = None) -> dict[str, Any]:
    return await call_wellknown_tool("check_status", {"id": agent_id}, http_client=http_client)


async def resolve_agent_with_fallback(
    agent_id: str,
    http_client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    """Resolve an agent via Wellknown and fall back to MCP Registry GET /v0/servers if package link is absent."""
    record = await call_wellknown_tool("resolve_agent", {"id": agent_id}, http_client=http_client)
    if record.get("package") and record.get("ecosystem"):
        return record

    registry_url = os.environ.get("MCP_REGISTRY_URL", _MCP_REGISTRY_URL).strip()
    if http_client is not None:
        resp = await http_client.get(registry_url, params={"search": agent_id}, timeout=10.0)
    else:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(registry_url, params={"search": agent_id})
    resp.raise_for_status()
    servers = resp.json().get("servers", [])
    if servers:
        first = servers[0]
        packages = first.get("packages", [])
        if packages:
            return {
                **record,
                "source": "mcp_registry_fallback",
                "ecosystem": packages[0].get("registry_name", "npm"),
                "package": packages[0].get("name", agent_id),
            }
    return record


def diff_remote_snapshot(server_id: str, current_snapshot: dict[str, Any]) -> dict[str, Any]:
    """Snapshot Wellknown declared-versus-observed record and diff against the previous snapshot."""
    prev = _REMOTE_SNAPSHOTS.get(server_id)
    _REMOTE_SNAPSHOTS[server_id] = current_snapshot
    if prev is None:
        return {"changed": False, "first_seen": True, "changes": {}}

    changes: dict[str, Any] = {}
    for key in set(prev.keys()) | set(current_snapshot.keys()):
        if prev.get(key) != current_snapshot.get(key):
            changes[key] = {"before": prev.get(key), "after": current_snapshot.get(key)}
    return {"changed": bool(changes), "first_seen": False, "changes": changes}
