from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from update_gate.models import (
    AuditRecord,
    AuditRequest,
    PinRecord,
    PinRequest,
)
from update_gate.runner import run_audit_flow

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
    """Execute full Update Gate pipeline via the deep AuditRunner seam."""
    try:
        record = await run_audit_flow(req, local_fixtures=_LOCAL_FIXTURES)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    _AUDITS[record.id] = record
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
