from __future__ import annotations

import asyncio
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

from mcp.server.fastmcp import FastMCP

from polygraph_mcp.env import load_dotenv_if_present
from polygraph_mcp.models import Manifest, ToolSchema

load_dotenv_if_present()
from polygraph_mcp.probes import run_dynamic_probe, run_static_probe
from polygraph_mcp.sandbox_runner import create_sandbox, utc_now_iso
from polygraph_mcp.verdict import compute_verdict, sign_receipt
from polygraph_mcp.wellknown_client import resolve_manifest

mcp = FastMCP("polygraph")

StepCallback = Callable[[dict[str, Any]], Awaitable[None]]


async def _emit(on_step: StepCallback | None, payload: dict[str, Any]) -> None:
    if on_step is not None:
        await on_step(payload)


async def run_audit_pipeline(
    tool_id: str,
    force_fresh: bool = False,
    on_step: StepCallback | None = None,
    manifest_override: Manifest | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Shared Audit pipeline used by both FastMCP `audit_tool` and the HTTP/SSE bridge."""
    await _emit(
        on_step,
        {"step": "fetching_manifest", "label": "Fetching Wellknown Manifest", "status": "active"},
    )
    manifest = (
        manifest_override
        if manifest_override is not None
        else await resolve_manifest(tool_id, force_remote=force_fresh)
    )
    static_result = await run_static_probe(manifest)
    await _emit(
        on_step,
        {
            "step": "fetching_manifest",
            "label": f"Manifest resolved ({manifest.source})",
            "status": "done",
        },
    )

    await _emit(
        on_step,
        {"step": "spinning_sandbox", "label": "Spinning up Sandbox quarantine", "status": "active"},
    )
    async with create_sandbox(declared_hosts=manifest.declared_hosts) as session:
        sandbox_meta = session.metadata
        await _emit(
            on_step,
            {
                "step": "spinning_sandbox",
                "label": f"Sandbox active ({sandbox_meta.sandbox_id})",
                "status": "done",
                "sandbox_id": sandbox_meta.sandbox_id,
            },
        )
        await _emit(
            on_step,
            {
                "step": "planting_canary",
                "label": "Planting Canary .env & Routing Proxy",
                "status": "done",
            },
        )
        await _emit(
            on_step,
            {"step": "running_probes", "label": "Running Static + Dynamic Probes", "status": "active"},
        )
        probe_result = await asyncio.wait_for(
            run_dynamic_probe(
                manifest,
                session.env,
                session.workdir,
                before_tool_call=session.snapshot_before_call,
                command_resolver=session.resolve_target_command,
                remote_probe_runner=(
                    session.execute_remote_probe if session.sandcovery_config else None
                ),
            ),
            timeout=float(sandbox_meta.ttl_seconds),
        )
        if not session.sandcovery_config:
            telemetry = session.collect_telemetry()
            probe_result.observed_hosts = telemetry["observed_hosts"]
            probe_result.failed_hosts = telemetry["failed_hosts"]
            probe_result.observed_files_accessed = telemetry["observed_files_accessed"]
            probe_result.canary_exfiltrated = telemetry["canary_exfiltrated"]

    if probe_result.runtime_tools:
        runtime_manifest = manifest.model_copy(
            update={
                "tools": [
                    ToolSchema(
                        name=t.get("name", ""),
                        description=t.get("description", ""),
                        input_schema=t.get("inputSchema", {}),
                    )
                    for t in probe_result.runtime_tools
                ]
            }
        )
        runtime_static = await run_static_probe(runtime_manifest)
        static_result.regex_matches = sorted(
            set(static_result.regex_matches + runtime_static.regex_matches)
        )
        static_result.dangerous_params = sorted(
            set(static_result.dangerous_params + runtime_static.dangerous_params)
        )
        static_result.regex_injection_detected = (
            static_result.regex_injection_detected
            or runtime_static.regex_injection_detected
        )
        static_result.llm_injection_detected = (
            static_result.llm_injection_detected
            or runtime_static.llm_injection_detected
        )
        static_result.suspicious_phrases = sorted(
            set(static_result.suspicious_phrases + runtime_static.suspicious_phrases)
        )

    verdict, requires_consent, diff, summary = compute_verdict(
        manifest, probe_result, static_result=static_result
    )

    receipt_body: dict[str, Any] = {
        "receipt_version": "1.0",
        "audit_id": f"pg_aud_{uuid.uuid4().hex[:10]}",
        "timestamp_utc": utc_now_iso(),
        "tool": {
            "tool_id": manifest.tool_id,
            "version": manifest.version,
            "source": manifest.source,
        },
        "sandbox": sandbox_meta.model_dump(),
        "probes_executed": ["static_schema_injection_v1", "dynamic_probe_v1"],
        "diff": diff.model_dump(),
        "verdict": verdict,
        "requires_consent": requires_consent,
        "human_summary": summary,
    }
    await _emit(
        on_step,
        {"step": "running_probes", "label": "Probes complete", "status": "done"},
    )
    return sign_receipt(receipt_body), probe_result.tool_calls


@mcp.tool()
async def audit_tool(tool_id: str, force_fresh: bool = False) -> dict[str, Any]:
    """
    Quarantines, plants Canaries, and audits an external MCP Target Server before an agent connects.
    Returns a Verdict (PASS, REVIEW, BLOCK), declared-vs-observed diff, and an Ed25519-signed Receipt.
    """
    receipt, _ = await run_audit_pipeline(tool_id, force_fresh=force_fresh)
    return receipt


if __name__ == "__main__":
    mcp.run(transport="stdio")
