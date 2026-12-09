from __future__ import annotations

import json
from typing import Any

import httpx


async def request_response(
    method: str,
    url: str,
    *,
    http_client: httpx.AsyncClient | None = None,
    timeout: float = 10.0,
    **kwargs: Any,
) -> httpx.Response:
    """Shared HTTP transport seam handling optional injected AsyncClient."""
    if http_client is not None:
        resp = await http_client.request(method, url, timeout=timeout, **kwargs)
    else:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            resp = await client.request(method, url, **kwargs)
    resp.raise_for_status()
    return resp


async def request_json(
    method: str,
    url: str,
    *,
    http_client: httpx.AsyncClient | None = None,
    timeout: float = 10.0,
    **kwargs: Any,
) -> dict[str, Any]:
    resp = await request_response(
        method, url, http_client=http_client, timeout=timeout, **kwargs
    )
    return resp.json()


async def request_bytes(
    url: str,
    *,
    http_client: httpx.AsyncClient | None = None,
    timeout: float = 15.0,
) -> bytes:
    resp = await request_response(
        "GET", url, http_client=http_client, timeout=timeout
    )
    return resp.content


async def post_streamable_mcp(
    url: str,
    rpc_payload: dict[str, Any],
    *,
    headers: dict[str, str],
    http_client: httpx.AsyncClient | None = None,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """Send a JSON-RPC request over Streamable HTTP and parse JSON or SSE result."""
    merged_headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        **headers,
    }
    resp = await request_response(
        "POST",
        url,
        http_client=http_client,
        timeout=timeout,
        json=rpc_payload,
        headers=merged_headers,
    )
    ctype = resp.headers.get("content-type", "")
    if "text/event-stream" in ctype:
        for line in resp.text.splitlines():
            if line.startswith("data: "):
                return json.loads(line[6:]).get("result", {})
        return {}
    return resp.json().get("result", {})
