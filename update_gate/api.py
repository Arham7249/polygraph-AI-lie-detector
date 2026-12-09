from __future__ import annotations

import os
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from update_gate.differ import compute_deterministic_verdict, diff_directories
from update_gate.fetcher import fetch_npm_versions, fetch_pypi_versions
from update_gate.fixtures import build_postmark_replay_fixture, build_synthetic_mutations
from update_gate.judge import judge_with_grok
from update_gate.models import (
    AuditRecord,
    AuditRequest,
    PinRecord,
    PinRequest,
)
from update_gate.sandbox_diff import compare_outbound_payloads, run_node_with_hook

app = FastAPI(title="Update Gate API", version="0.1.0")
_security = HTTPBearer(auto_error=False)

_AUDITS: dict[str, AuditRecord] = {}
_PINS: dict[str, PinRecord] = {}
_LOCAL_FIXTURES: dict[tuple[str, str, str, str], tuple[Path, Path]] = {}


def register_local_fixture(
    ecosystem: str,
    package: str,
    from_version: str,
    to_version: str,
    dir_a: Path,
    dir_b: Path,
) -> None:
    _LOCAL_FIXTURES[(ecosystem, package, from_version, to_version)] = (dir_a, dir_b)


def _expected_api_key() -> str:
    return os.environ.get("UPDATE_GATE_API_KEY", "dev-update-gate-key").strip()


def require_bearer_auth(
    credentials: HTTPAuthorizationCredentials | None = Depends(_security),
    x_api_key: str | None = Header(default=None),
) -> str:
    expected = _expected_api_key()
    token = credentials.credentials if credentials else (x_api_key or "")
    if not token or token != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing Bearer API key")
    return token


async def run_audit(req: AuditRequest) -> AuditRecord:
    """Execute full Update Gate pipeline: resolve -> diff -> sandbox hook -> deterministic + Grok judge."""
    key = (req.ecosystem, req.package, req.from_version, req.to_version)
    provenance_regression = False

    with tempfile.TemporaryDirectory(prefix="ug_audit_") as tmp_dir:
        if key in _LOCAL_FIXTURES:
            dir_a, dir_b = _LOCAL_FIXTURES[key]
        elif req.package == "postmark-mcp-replay":
            dir_a, dir_b = build_postmark_replay_fixture()
        elif req.package in build_synthetic_mutations():
            dir_a, dir_b = build_synthetic_mutations()[req.package]
        elif req.ecosystem == "npm":
            fetched = await fetch_npm_versions(
                req.package, req.from_version, req.to_version, Path(tmp_dir)
            )
            dir_a, dir_b = fetched.dir_a, fetched.dir_b
            provenance_regression = fetched.provenance_regression
        elif req.ecosystem == "pypi":
            fetched = await fetch_pypi_versions(
                req.package, req.from_version, req.to_version, Path(tmp_dir)
            )
            dir_a, dir_b = fetched.dir_a, fetched.dir_b
            provenance_regression = fetched.provenance_regression
        else:
            raise HTTPException(
                status_code=404,
                detail=f"Package versions not found: {key}",
            )

        raw_diff, static_findings = diff_directories(dir_a, dir_b)
        payload_diff: dict[str, Any] = {}
        runtime_findings = []
        if (dir_a / "index.js").is_file() and (dir_b / "index.js").is_file():
            logs_a = run_node_with_hook(dir_a / "index.js", dir_a)
            logs_b = run_node_with_hook(dir_b / "index.js", dir_b)
            payload_diff, runtime_findings = compare_outbound_payloads(logs_a, logs_b)

        findings = static_findings + runtime_findings
        det_verdict = compute_deterministic_verdict(
            findings, provenance_regression=provenance_regression
        )
        final_verdict, explanation = await judge_with_grok(
            findings, payload_diff=payload_diff, deterministic_verdict=det_verdict
        )

    audit_id = f"ug_{uuid.uuid4().hex[:10]}"
    record = AuditRecord(
        id=audit_id,
        ecosystem=req.ecosystem,
        package=req.package,
        from_version=req.from_version,
        to_version=req.to_version,
        status="completed",
        verdict=final_verdict,
        deterministic_verdict=det_verdict,
        findings=findings,
        raw_diff=raw_diff,
        explanation=explanation,
        provenance_regression=provenance_regression,
        payload_diff=payload_diff,
    )
    _AUDITS[audit_id] = record
    return record


@app.post("/v1/audits", status_code=201)
async def create_audit(
    req: AuditRequest, _: str = Depends(require_bearer_auth)
) -> AuditRecord:
    return await run_audit(req)


@app.get("/v1/audits/{audit_id}")
async def get_audit(
    audit_id: str, _: str = Depends(require_bearer_auth)
) -> dict[str, Any]:
    record = _AUDITS.get(audit_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Audit not found")
    return record.model_dump(exclude={"raw_diff"})


@app.get("/v1/audits/{audit_id}/diff")
async def get_audit_diff(
    audit_id: str, _: str = Depends(require_bearer_auth)
) -> dict[str, str]:
    record = _AUDITS.get(audit_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Audit not found")
    return {"id": record.id, "diff": record.raw_diff}


@app.post("/v1/pins", status_code=201)
async def create_pin(
    req: PinRequest, _: str = Depends(require_bearer_auth)
) -> PinRecord:
    pin_id = f"pin_{uuid.uuid4().hex[:10]}"
    pin = PinRecord(
        id=pin_id,
        ecosystem=req.ecosystem,
        package=req.package,
        version=req.version,
        fingerprint=req.fingerprint,
        created_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    _PINS[f"{req.ecosystem}:{req.package}:{req.version}"] = pin
    return pin
