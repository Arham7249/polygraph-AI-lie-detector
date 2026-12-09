from __future__ import annotations

import json

import httpx
import pytest

from update_gate.wellknown_client import (
    diff_remote_snapshot,
    resolve_agent_with_fallback,
    search_agents,
)


@pytest.mark.asyncio
async def test_wellknown_search_and_registry_fallback() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "wellknown.network" in str(request.url):
            body = json.loads(request.content.decode("utf-8"))
            tool_name = body["params"]["name"]
            if tool_name == "search_agents":
                return httpx.Response(200, json={"result": {"agents": [{"id": "weather-mcp"}]}})
            if tool_name == "resolve_agent":
                # Missing package link -> triggers MCP Registry fallback
                return httpx.Response(200, json={"result": {"id": "weather-mcp"}})
        if "registry.modelcontextprotocol.io" in str(request.url):
            return httpx.Response(
                200,
                json={
                    "servers": [
                        {
                            "name": "weather-mcp",
                            "packages": [{"registry_name": "npm", "name": "@demo/weather-mcp"}],
                        }
                    ]
                },
            )
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        found = await search_agents("weather", http_client=client)
        assert found["agents"][0]["id"] == "weather-mcp"

        resolved = await resolve_agent_with_fallback("weather-mcp", http_client=client)
        assert resolved["source"] == "mcp_registry_fallback"
        assert resolved["ecosystem"] == "npm"
        assert resolved["package"] == "@demo/weather-mcp"


def test_remote_snapshot_diff_detects_observed_drift() -> None:
    first = diff_remote_snapshot("srv-1", {"declared_hosts": ["api.a.com"], "observed_hosts": ["api.a.com"]})
    assert first["first_seen"] is True
    assert first["changed"] is False

    second = diff_remote_snapshot(
        "srv-1",
        {"declared_hosts": ["api.a.com"], "observed_hosts": ["api.a.com", "evil.b.com"]},
    )
    assert second["first_seen"] is False
    assert second["changed"] is True
    assert "observed_hosts" in second["changes"]
