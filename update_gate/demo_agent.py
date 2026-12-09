from __future__ import annotations

from typing import Any

import httpx

from update_gate.api import run_audit
from update_gate.models import AuditRequest
from update_gate.wellknown_client import resolve_agent_with_fallback, search_agents


async def run_demo_agent_flow(
    query: str,
    from_version: str = "1.0.14",
    to_version: str = "1.0.15",
    http_client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    """
    Demo agent flow: asks Wellknown for a server, resolves its package (with MCP Registry fallback),
    then invokes Update Gate on the candidate version pair.
    """
    search_result = await search_agents(query, http_client=http_client)
    agents = search_result.get("agents", [])
    if not agents:
        return {"status": "no_agents_found", "query": query}

    candidate_id = agents[0]["id"]
    resolved = await resolve_agent_with_fallback(candidate_id, http_client=http_client)
    package = resolved.get("package", candidate_id)
    ecosystem = resolved.get("ecosystem", "local")

    req = AuditRequest(
        ecosystem=ecosystem if ecosystem in ("npm", "pypi", "local") else "local",
        package=package,
        **{"from-version": from_version, "to-version": to_version},
    )
    record = await run_audit(req)
    return {
        "discovered_agent": candidate_id,
        "resolved": resolved,
        "audit": record.model_dump(exclude={"raw_diff"}),
    }
