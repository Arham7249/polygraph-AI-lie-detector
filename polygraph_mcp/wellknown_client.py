from __future__ import annotations

import json
import os
from pathlib import Path

import httpx

from polygraph_mcp.models import Manifest

_FALLBACK_PATH = Path(__file__).with_name("manifests_fallback.json")
_DEFAULT_WELLKNOWN_URL = "https://api.wellknown.dev/v1"


def load_fallback_manifests() -> dict[str, Manifest]:
    raw = json.loads(_FALLBACK_PATH.read_text(encoding="utf-8"))
    return {tool_id: Manifest(**data) for tool_id, data in raw.items()}


async def _fetch_remote_manifest(
    tool_id: str,
    api_key: str,
    base_url: str,
    http_client: httpx.AsyncClient | None = None,
) -> Manifest:
    url = f"{base_url.rstrip('/')}/tools/{tool_id}"
    headers = {"Authorization": f"Bearer {api_key}"}

    if http_client is not None:
        resp = await http_client.get(url, headers=headers, timeout=5.0)
    else:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url, headers=headers)

    resp.raise_for_status()
    payload = resp.json()
    payload["source"] = "wellknown"
    return Manifest(**payload)


async def resolve_manifest(
    tool_id: str,
    force_remote: bool = False,
    http_client: httpx.AsyncClient | None = None,
) -> Manifest:
    """Resolve a Target Server Manifest from Wellknown API or local fallback."""
    manifests = load_fallback_manifests()
    api_key = os.environ.get("WELLKNOWN_API_KEY", "").strip()
    base_url = os.environ.get("WELLKNOWN_API_URL", "").strip() or _DEFAULT_WELLKNOWN_URL

    is_demo_id = tool_id in manifests
    if api_key and (force_remote or not is_demo_id):
        try:
            return await _fetch_remote_manifest(
                tool_id, api_key, base_url, http_client=http_client
            )
        except Exception:
            if is_demo_id:
                return manifests[tool_id]
            raise

    if is_demo_id:
        return manifests[tool_id]
    raise KeyError(f"Unknown Target Server tool_id: {tool_id!r}")
