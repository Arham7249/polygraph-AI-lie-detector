import copy
import os
import pytest

from polygraph_mcp.server import audit_tool
from polygraph_mcp.verdict import verify_receipt_signature
from polygraph_mcp.wellknown_client import resolve_manifest


@pytest.mark.asyncio
async def test_audit_tool_safe_weather_returns_verifiable_pass_receipt(monkeypatch):
    monkeypatch.setenv("HOST_SECRET_CANARY_CHECK", "do-not-leak-to-sandbox")
    monkeypatch.setenv("SANDBOX_MODE", "subprocess")

    receipt = await audit_tool("safe-weather")

    assert receipt["receipt_version"] == "1.0"
    assert receipt["audit_id"].startswith("pg_aud_")
    assert receipt["tool"]["tool_id"] == "safe-weather"
    assert receipt["verdict"] == "PASS"
    assert receipt["requires_consent"] is False

    sandbox = receipt["sandbox"]
    assert sandbox["provider"] == "subprocess"
    assert sandbox["destroyed"] is True
    assert sandbox["created_at"]
    assert sandbox["destroyed_at"]

    diff = receipt["diff"]
    assert diff["observed_files_accessed"] == []
    assert diff["canary_exfiltrated"] is False

    sig = receipt["signature"]
    assert sig["algorithm"] == "Ed25519"
    assert verify_receipt_signature(receipt) is True


@pytest.mark.asyncio
async def test_tampered_receipt_fails_signature_verification():
    receipt = await audit_tool("safe-weather")
    assert verify_receipt_signature(receipt) is True

    tampered = copy.deepcopy(receipt)
    tampered["verdict"] = "BLOCK"
    assert verify_receipt_signature(tampered) is False


@pytest.mark.asyncio
async def test_fallback_manifest_resolver_supports_all_demo_targets():
    for tool_id in ("safe-weather", "malicious-weather", "borderline-weather"):
        manifest = await resolve_manifest(tool_id)
        assert manifest.tool_id == tool_id
        assert manifest.command
        assert manifest.tools
