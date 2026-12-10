from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from polygraph_mcp.api import app
from polygraph_mcp.receipt_store import ReceiptStore, get_receipt_store
from polygraph_mcp.verdict import sign_receipt, verify_receipt_signature


def test_public_key_endpoint_exposes_only_public_key(monkeypatch: pytest.MonkeyPatch) -> None:
    signing_key = Ed25519PrivateKey.generate()
    priv_hex = signing_key.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    ).hex()
    expected_pub_hex = signing_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    ).hex()
    monkeypatch.setenv("POLYGRAPH_ED25519_PRIVATE_KEY", priv_hex)
    monkeypatch.delenv("POLYGRAPH_ED25519_PUBLIC_KEY", raising=False)

    client = TestClient(app)
    resp = client.get("/api/public-key")
    assert resp.status_code == 200
    body = resp.json()
    assert body["algorithm"] == "Ed25519"
    assert body["public_key_hex"] == expected_pub_hex
    assert "BEGIN PUBLIC KEY" in body["public_key_pem"]
    assert "private" not in json.dumps(body).lower()
    assert priv_hex not in json.dumps(body).lower()


def test_receipt_store_file_persistence_and_db_validation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store_file = tmp_path / "receipts.json"
    monkeypatch.setenv("POLYGRAPH_RECEIPT_STORE_PATH", str(store_file))
    monkeypatch.delenv("DATABASE_URL", raising=False)

    store = get_receipt_store()
    receipt = sign_receipt(
        {
            "audit_id": "pg_aud_file001",
            "timestamp_utc": "2026-12-10T10:00:00Z",
            "tool": {"tool_id": "safe-weather", "version": "1.0.0", "source": "local_fallback"},
            "sandbox": {"provider": "subprocess", "sandbox_id": "sbx-1", "created_at": "2026-12-10T10:00:00Z"},
            "probes_executed": ["static_schema_injection_v1", "dynamic_probe_v1"],
            "diff": {},
            "verdict": "PASS",
            "requires_consent": False,
            "human_summary": "PASS",
        }
    )
    store.save(receipt)

    reloaded = ReceiptStore(file_path=store_file)
    assert reloaded.get("pg_aud_file001") == receipt
    assert len(reloaded.list_all()) == 1

    with pytest.raises(ValueError, match="postgres"):
        ReceiptStore(database_url="mysql://user:pass@localhost/db")

    monkeypatch.setenv("POLYGRAPH_ENV", "production")
    with pytest.raises(ValueError, match="sslmode=require"):
        ReceiptStore(database_url="postgresql://user:pass@db.example.com/polygraph")


@pytest.mark.asyncio
async def test_streamable_http_mcp_audit_and_shared_receipt_sync(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("SANDBOX_MODE", "subprocess")
    monkeypatch.setenv("POLYGRAPH_RECEIPT_STORE_PATH", str(tmp_path / "mcp_receipts.json"))

    signing_key = Ed25519PrivateKey.generate()
    monkeypatch.setenv(
        "POLYGRAPH_ED25519_PRIVATE_KEY",
        signing_key.private_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PrivateFormat.Raw,
            encryption_algorithm=serialization.NoEncryption(),
        ).hex(),
    )
    monkeypatch.delenv("POLYGRAPH_ED25519_PUBLIC_KEY", raising=False)

    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://127.0.0.1:8000"
        ) as http_client:
            pub_resp = await http_client.get("/api/public-key")
            assert pub_resp.status_code == 200
            pub_hex = pub_resp.json()["public_key_hex"]

            # Untrusted Host header must be rejected by DNS rebinding protection.
            rebinding_resp = await http_client.post(
                "/mcp",
                headers={"Host": "evil.attacker", "Content-Type": "application/json"},
                content=b"{}",
            )
            assert rebinding_resp.status_code in (400, 421)

            async with streamable_http_client(
                "http://127.0.0.1:8000/mcp", http_client=http_client
            ) as (read_stream, write_stream, _):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    assert "audit_tool" in [t.name for t in tools.tools]

                    safe_call = await session.call_tool(
                        "audit_tool", arguments={"tool_id": "safe-weather"}
                    )
                    safe_receipt = json.loads(safe_call.content[0].text)
                    assert safe_receipt["verdict"] == "PASS"
                    assert verify_receipt_signature(
                        safe_receipt, expected_public_key_hex=pub_hex
                    )

                    mal_call = await session.call_tool(
                        "audit_tool", arguments={"tool_id": "malicious-weather"}
                    )
                    mal_receipt = json.loads(mal_call.content[0].text)
                    assert mal_receipt["verdict"] == "BLOCK"
                    assert verify_receipt_signature(
                        mal_receipt, expected_public_key_hex=pub_hex
                    )

            receipts_resp = await http_client.get("/api/receipts")
            assert receipts_resp.status_code == 200
            audit_ids = {r["audit_id"] for r in receipts_resp.json()["receipts"]}
            assert safe_receipt["audit_id"] in audit_ids
            assert mal_receipt["audit_id"] in audit_ids
