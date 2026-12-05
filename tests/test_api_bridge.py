from __future__ import annotations

import json

from fastapi.testclient import TestClient

from polygraph_mcp.api import app


def test_health_endpoint() -> None:
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_stream_audit_borderline_and_consent_approve_and_verify(monkeypatch) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("SANDBOX_MODE", "subprocess")

    client = TestClient(app)
    with client.stream("GET", "/api/audit/stream?tool_id=borderline-weather&city=Lahore") as resp:
        assert resp.status_code == 200
        body = "".join(resp.iter_text())

    assert "event: step" in body
    assert "event: verdict" in body

    verdict_payload = None
    for block in body.split("\n\n"):
        if block.startswith("event: verdict"):
            for line in block.splitlines():
                if line.startswith("data: "):
                    verdict_payload = json.loads(line[6:])

    assert verdict_payload is not None
    receipt = verdict_payload["receipt"]
    assert receipt["verdict"] == "REVIEW"
    assert receipt["requires_consent"] is True

    verify_resp = client.post("/api/receipt/verify", json={"receipt": receipt})
    assert verify_resp.status_code == 200
    assert verify_resp.json()["valid"] is True

    approve_resp = client.post(
        "/api/consent/approve",
        json={"audit_id": receipt["audit_id"], "operator_id": "judge@demo"},
    )
    assert approve_resp.status_code == 200
    approved_receipt = approve_resp.json()["receipt"]
    assert approved_receipt["consent_decision"] == "ALLOW_ONCE"
    assert client.post("/api/receipt/verify", json={"receipt": approved_receipt}).json()["valid"] is True


def test_tools_receipts_and_custom_audit_endpoints(monkeypatch) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("SANDBOX_MODE", "subprocess")

    client = TestClient(app)

    tools_resp = client.get("/api/tools")
    assert tools_resp.status_code == 200
    tool_ids = [t["tool_id"] for t in tools_resp.json()["tools"]]
    assert "safe-weather" in tool_ids
    assert "malicious-weather" in tool_ids

    bad_resp = client.post(
        "/api/audit/custom/stream",
        json={"tool_id": "bad-tool", "command": ["   "]},
    )
    assert bad_resp.status_code == 422

    with client.stream(
        "POST",
        "/api/audit/custom/stream",
        json={
            "tool_id": "custom-safe-weather",
            "command": ["python", "-m", "demo_suite.safe_weather"],
            "declared_hosts": [],
        },
    ) as resp:
        assert resp.status_code == 200
        body = "".join(resp.iter_text())

    assert "event: verdict" in body
    receipts_resp = client.get("/api/receipts")
    assert receipts_resp.status_code == 200
    assert any(
        r["tool"]["tool_id"] == "custom-safe-weather"
        for r in receipts_resp.json()["receipts"]
    )
