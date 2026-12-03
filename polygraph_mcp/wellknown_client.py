import json
from pathlib import Path
from polygraph_mcp.models import Manifest

_FALLBACK_PATH = Path(__file__).with_name("manifests_fallback.json")


def load_fallback_manifests() -> dict[str, Manifest]:
    raw = json.loads(_FALLBACK_PATH.read_text(encoding="utf-8"))
    return {tool_id: Manifest(**data) for tool_id, data in raw.items()}


async def resolve_manifest(tool_id: str) -> Manifest:
    """Resolve a Target Server Manifest from Wellknown or local fallback."""
    manifests = load_fallback_manifests()
    if tool_id in manifests:
        return manifests[tool_id]
    raise KeyError(f"Unknown Target Server tool_id: {tool_id!r}")
