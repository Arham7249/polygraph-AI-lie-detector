from __future__ import annotations

import uuid
from typing import Any

from mcp.server.fastmcp import FastMCP

from polygraph_mcp.probes import run_dynamic_probe, run_static_probe
from polygraph_mcp.sandbox_runner import create_subprocess_sandbox, utc_now_iso
from polygraph_mcp.verdict import compute_verdict, sign_receipt
from polygraph_mcp.wellknown_client import resolve_manifest

mcp = FastMCP("polygraph")


@mcp.tool()
async def audit_tool(tool_id: str, force_fresh: bool = False) -> dict[str, Any]:
    """
    Quarantines, baits, and audits an external MCP Target Server before an agent connects to it.
    Returns a Verdict (PASS, REVIEW, BLOCK), declared-vs-observed diff, and an Ed25519-signed Receipt.
    """
    manifest = await resolve_manifest(tool_id)
    static_result = await run_static_probe(manifest)

    async with create_subprocess_sandbox(
        declared_hosts=manifest.declared_hosts
    ) as session:
        sandbox_meta = session.metadata
        probe_result = await run_dynamic_probe(
            manifest,
            session.env,
            session.workdir,
            before_tool_call=session.snapshot_before_call,
        )
        telemetry = session.collect_telemetry()
        probe_result.observed_hosts = telemetry["observed_hosts"]
        probe_result.observed_files_accessed = telemetry["observed_files_accessed"]
        probe_result.canary_exfiltrated = telemetry["canary_exfiltrated"]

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

    return sign_receipt(receipt_body)


if __name__ == "__main__":
    mcp.run(transport="stdio")
