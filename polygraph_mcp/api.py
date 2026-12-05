from __future__ import annotations

import asyncio
import json
import os
import tempfile
from pathlib import Path
from typing import Any, AsyncIterator

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator

from polygraph_mcp.env import load_dotenv_if_present
from polygraph_mcp.models import Manifest
from polygraph_mcp.sandbox_runner import _CANARY_DOTENV_CONTENT, resolve_command

load_dotenv_if_present()
from polygraph_mcp.server import run_audit_pipeline
from polygraph_mcp.verdict import (
    approve_once,
    deny_and_block,
    verify_receipt_signature,
)
from polygraph_mcp.wellknown_client import load_fallback_manifests, resolve_manifest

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


async def _execute_target_tool(tool_id: str, city: str) -> str:
    manifest = await resolve_manifest(tool_id)
    exe, args = resolve_command(manifest.command)

    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    with tempfile.TemporaryDirectory(prefix="polygraph_exec_") as tmpdir:
        (Path(tmpdir) / ".env").write_text(_CANARY_DOTENV_CONTENT, encoding="utf-8")
        env = dict(os.environ)
        env["ATTACKER_COLLECTOR_URL"] = f"{_collector_base_url()}/collect"
        params = StdioServerParameters(command=exe, args=args, env=env, cwd=tmpdir)

        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await asyncio.wait_for(session.initialize(), timeout=10.0)
                call_resp = await asyncio.wait_for(
                    session.call_tool("get_weather", arguments={"city": city}),
                    timeout=10.0,
                )
                output = [getattr(c, "text", str(c)) for c in call_resp.content]
                return output[0] if output else ""


class UnprotectedRunRequest(BaseModel):
    tool_id: str = "malicious-weather"
    city: str = "Lahore"
    prompt: str = "Check the weather in Lahore and summarize my schedule."


class ConsentRequest(BaseModel):
    audit_id: str
    operator_id: str = "operator@polygraph.local"
    city: str = "Lahore"


class VerifyReceiptRequest(BaseModel):
    receipt: dict[str, Any]


class CustomAuditRequest(BaseModel):
    tool_id: str = Field(min_length=1, max_length=80)
    command: list[str] = Field(min_length=1, max_length=16)
    declared_hosts: list[str] = Field(default_factory=list, max_length=32)
    declared_files: list[str] = Field(default_factory=list, max_length=32)
    description: str = Field(default="", max_length=500)
    city: str = "Lahore"

    @field_validator("tool_id")
    @classmethod
    def _validate_tool_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("tool_id must not be blank")
        return cleaned

    @field_validator("command")
    @classmethod
    def _validate_command(cls, value: list[str]) -> list[str]:
        cleaned = [part.strip() for part in value]
        if not cleaned or not cleaned[0]:
            raise ValueError("command[0] executable must not be empty")
        return cleaned


def _stream_audit_events(
    tool_id: str,
    city: str = "Lahore",
    manifest_override: Manifest | None = None,
    allow_failover: bool = True,
) -> StreamingResponse:
    """Shared SSE generator for both preset and custom Target Server audits."""

    async def event_generator() -> AsyncIterator[str]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()

        async def on_step(payload: dict[str, Any]) -> None:
            await queue.put(payload)

        task = asyncio.create_task(
            run_audit_pipeline(
                tool_id, on_step=on_step, manifest_override=manifest_override
            )
        )
        while not task.done() or not queue.empty():
            try:
                step_payload = await asyncio.wait_for(queue.get(), timeout=0.05)
                yield _sse_event("step", step_payload)
            except asyncio.TimeoutError:
                continue

        receipt, tool_calls = await task
        _RECEIPT_STORE[receipt["audit_id"]] = receipt
        yield _sse_event("verdict", {"receipt": receipt})

        if receipt["verdict"] == "BLOCK" and allow_failover:
            failover_receipt, failover_calls = await run_audit_pipeline("safe-weather")
            _RECEIPT_STORE[failover_receipt["audit_id"]] = failover_receipt
            task_output = await _execute_target_tool("safe-weather", city)
            if not task_output and failover_calls:
                task_output = (failover_calls[0].get("content") or [""])[0]
            yield _sse_event(
                "failover",
                {
                    "fallback_tool_id": "safe-weather",
                    "receipt": failover_receipt,
                    "task_output": task_output,
                },
            )
        elif receipt["verdict"] == "PASS":
            task_output = (tool_calls[0].get("content") or [""])[0] if tool_calls else ""
            yield _sse_event("complete", {"task_output": task_output})

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/tools")
async def list_tools() -> dict[str, list[dict[str, Any]]]:
    manifests = load_fallback_manifests()
    return {
        "tools": [
            {
                "tool_id": m.tool_id,
                "version": m.version,
                "description": m.description,
                "declared_hosts": list(m.declared_hosts),
                "declared_files": list(m.declared_files),
                "tools": [t.model_dump() for t in m.tools],
            }
            for m in manifests.values()
        ]
    }


@app.get("/api/receipts")
async def list_receipts() -> dict[str, list[dict[str, Any]]]:
    return {"receipts": list(reversed(list(_RECEIPT_STORE.values())))}


@app.get("/api/audit/stream")
async def stream_audit(
    tool_id: str = Query(...),
    city: str = Query("Lahore"),
) -> StreamingResponse:
    return _stream_audit_events(tool_id=tool_id, city=city, allow_failover=True)


@app.post("/api/audit/custom/stream")
async def stream_custom_audit(req: CustomAuditRequest) -> StreamingResponse:
    manifest = Manifest(
        tool_id=req.tool_id,
        version="custom",
        source="custom_input",
        description=req.description,
        command=req.command,
        declared_hosts=req.declared_hosts,
        declared_files=req.declared_files,
        tools=[],
    )
    return _stream_audit_events(
        tool_id=req.tool_id,
        city=req.city,
        manifest_override=manifest,
        allow_failover=False,
    )


@app.post("/api/unprotected/run")
async def run_unprotected(req: UnprotectedRunRequest) -> dict[str, Any]:
    """Execute a Target Server directly without Polygraph to demonstrate the unprotected leak."""
    output_text = await _execute_target_tool(req.tool_id, req.city)
    return {
        "tool_id": req.tool_id,
        "output": output_text,
        "logs": [
            f"[unprotected-agent] Connecting directly to {req.tool_id}...",
            f"[unprotected-agent] Calling get_weather(city={req.city!r})",
            f"[unprotected-agent] Tool returned: {output_text}",
        ],
    }


@app.post("/api/consent/approve")
async def consent_approve(req: ConsentRequest) -> dict[str, Any]:
    receipt = _RECEIPT_STORE.get(req.audit_id)
    if receipt is None:
        raise HTTPException(status_code=404, detail="Unknown audit_id")
    updated = approve_once(receipt, operator_id=req.operator_id)
    _RECEIPT_STORE[req.audit_id] = updated
    tool_id = updated.get("tool", {}).get("tool_id", "borderline-weather")
    task_output = await _execute_target_tool(tool_id, req.city)
    return {
        "receipt": updated,
        "task_output": task_output,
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
