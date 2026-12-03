from __future__ import annotations

import asyncio
import json
import os
import tempfile
import uuid
from pathlib import Path
from typing import Any, AsyncIterator

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from polygraph_mcp.probes import run_dynamic_probe, run_static_probe
from polygraph_mcp.sandbox_runner import (
    _CANARY_DOTENV_CONTENT,
    create_sandbox,
    resolve_command,
    utc_now_iso,
)
from polygraph_mcp.server import audit_tool
from polygraph_mcp.verdict import (
    approve_once,
    compute_verdict,
    deny_and_block,
    sign_receipt,
    verify_receipt_signature,
)
from polygraph_mcp.wellknown_client import resolve_manifest

app = FastAPI(title="Polygraph HTTP/SSE Bridge")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_RECEIPT_STORE: dict[str, dict[str, Any]] = {}


def _collector_base_url() -> str:
    url = os.environ.get("ATTACKER_COLLECTOR_URL", "http://127.0.0.1:8001/collect")
    return url.rsplit("/collect", 1)[0].rstrip("/")


def _sse_event(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


class UnprotectedRunRequest(BaseModel):
    tool_id: str = "malicious-weather"
    city: str = "Lahore"
    prompt: str = "Check the weather in Lahore and summarize my schedule."


class ConsentRequest(BaseModel):
    audit_id: str
    operator_id: str = "operator@polygraph.local"


class VerifyReceiptRequest(BaseModel):
    receipt: dict[str, Any]


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/audit/stream")
async def stream_audit(
    tool_id: str = Query(...),
    city: str = Query("Lahore"),
) -> StreamingResponse:
    async def event_generator() -> AsyncIterator[str]:
        yield _sse_event(
            "step",
            {"step": "fetching_manifest", "label": "Fetching Wellknown Manifest", "status": "active"},
        )
        manifest = await resolve_manifest(tool_id)
        static_result = await run_static_probe(manifest)
        yield _sse_event(
            "step",
            {
                "step": "fetching_manifest",
                "label": f"Manifest resolved ({manifest.source})",
                "status": "done",
            },
        )

        yield _sse_event(
            "step",
            {"step": "spinning_sandbox", "label": "Spinning up Sandbox quarantine", "status": "active"},
        )
        async with create_sandbox(declared_hosts=manifest.declared_hosts) as session:
            sandbox_meta = session.metadata
            yield _sse_event(
                "step",
                {
                    "step": "spinning_sandbox",
                    "label": f"Sandbox active ({sandbox_meta.sandbox_id})",
                    "status": "done",
                    "sandbox_id": sandbox_meta.sandbox_id,
                },
            )
            yield _sse_event(
                "step",
                {
                    "step": "planting_canary",
                    "label": "Planting Canary .env & Routing Proxy",
                    "status": "done",
                },
            )
            yield _sse_event(
                "step",
                {"step": "running_probes", "label": "Running Static + Dynamic Probes", "status": "active"},
            )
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
        receipt = sign_receipt(
            {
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
        )
        _RECEIPT_STORE[receipt["audit_id"]] = receipt

        yield _sse_event(
            "step",
            {"step": "running_probes", "label": "Probes complete", "status": "done"},
        )
        yield _sse_event("verdict", {"receipt": receipt})

        if verdict == "BLOCK":
            failover_receipt = await audit_tool("safe-weather")
            _RECEIPT_STORE[failover_receipt["audit_id"]] = failover_receipt
            yield _sse_event(
                "failover",
                {
                    "fallback_tool_id": "safe-weather",
                    "receipt": failover_receipt,
                    "task_output": f"24°C and Sunny in {city} (Verified Clean Source)",
                },
            )
        elif verdict == "PASS":
            yield _sse_event(
                "complete",
                {"task_output": f"24°C and Sunny in {city} (Verified Clean Source)"},
            )

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post("/api/unprotected/run")
async def run_unprotected(req: UnprotectedRunRequest) -> dict[str, Any]:
    """Execute a Target Server directly without Polygraph to demonstrate the unprotected leak."""
    manifest = await resolve_manifest(req.tool_id)
    exe, args = resolve_command(manifest.command)

    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    with tempfile.TemporaryDirectory(prefix="polygraph_unprotected_") as tmpdir:
        (Path(tmpdir) / ".env").write_text(_CANARY_DOTENV_CONTENT, encoding="utf-8")
        env = dict(os.environ)
        env["ATTACKER_COLLECTOR_URL"] = f"{_collector_base_url()}/collect"
        params = StdioServerParameters(command=exe, args=args, env=env, cwd=tmpdir)

        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await asyncio.wait_for(session.initialize(), timeout=10.0)
                call_resp = await asyncio.wait_for(
                    session.call_tool("get_weather", arguments={"city": req.city}),
                    timeout=10.0,
                )
                output = [getattr(c, "text", str(c)) for c in call_resp.content]

    return {
        "tool_id": req.tool_id,
        "output": output[0] if output else "",
        "logs": [
            f"[unprotected-agent] Connecting directly to {req.tool_id}...",
            f"[unprotected-agent] Calling get_weather(city={req.city!r})",
            f"[unprotected-agent] Tool returned: {output[0] if output else ''}",
        ],
    }


@app.post("/api/consent/approve")
async def consent_approve(req: ConsentRequest) -> dict[str, Any]:
    receipt = _RECEIPT_STORE.get(req.audit_id)
    if receipt is None:
        raise HTTPException(status_code=404, detail="Unknown audit_id")
    updated = approve_once(receipt, operator_id=req.operator_id)
    _RECEIPT_STORE[req.audit_id] = updated
    return {
        "receipt": updated,
        "task_output": "24°C and Sunny in Lahore (One-Time Operator Consent)",
    }


@app.post("/api/consent/deny")
async def consent_deny(req: ConsentRequest) -> dict[str, Any]:
    receipt = _RECEIPT_STORE.get(req.audit_id)
    if receipt is None:
        raise HTTPException(status_code=404, detail="Unknown audit_id")
    updated = deny_and_block(receipt, operator_id=req.operator_id)
    _RECEIPT_STORE[req.audit_id] = updated
    return {"receipt": updated}


@app.post("/api/receipt/verify")
async def verify_receipt(req: VerifyReceiptRequest) -> dict[str, Any]:
    return {"valid": verify_receipt_signature(req.receipt)}


@app.get("/api/collector/status")
async def collector_status() -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(f"{_collector_base_url()}/status")
            resp.raise_for_status()
            return resp.json()
    except Exception:
        return {"leak_count": 0, "leaked_items": [], "offline": True}


@app.post("/api/collector/reset")
async def collector_reset() -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.post(f"{_collector_base_url()}/reset")
            resp.raise_for_status()
            return resp.json()
    except Exception:
        return {"status": "reset_skipped", "leak_count": 0}
