from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Verdict = Literal["ALLOW", "REVIEW", "BLOCK"]
Severity = Literal["low", "medium", "high", "critical"]


class Finding(BaseModel):
    type: str
    severity: Severity
    file: str
    line: int
    hunk: str
    explanation: str


class AuditRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    ecosystem: Literal["npm", "pypi", "local"] = "npm"
    package: str
    from_version: str = Field(alias="from-version")
    to_version: str = Field(alias="to-version")


class AuditRecord(BaseModel):
    id: str
    ecosystem: str
    package: str
    from_version: str
    to_version: str
    status: Literal["completed", "failed"] = "completed"
    verdict: Verdict
    deterministic_verdict: Verdict
    findings: list[Finding] = Field(default_factory=list)
    raw_diff: str = ""
    explanation: str = ""
    provenance_regression: bool = False
    payload_diff: dict[str, Any] = Field(default_factory=dict)


class PinRequest(BaseModel):
    ecosystem: str
    package: str
    version: str
    fingerprint: str


class PinRecord(BaseModel):
    id: str
    ecosystem: str
    package: str
    version: str
    fingerprint: str
    created_at: str
