from __future__ import annotations

import io
import socket
import tarfile
import zipfile

import httpx
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient

from polygraph_mcp.api import _RATE_LIMITER, _cors_settings, app
from polygraph_mcp.proxy import OutboundLoggingProxy, is_blocked_host_or_dns
from polygraph_mcp.sandbox_runner import create_sandbox
from polygraph_mcp.security import validate_production_config
from polygraph_mcp.server import audit_custom_server
from scripts.smoke_mcp_http import _BackgroundServer, _find_free_port, run_smoke
from update_gate.api import app as ug_app
from update_gate.fetcher import _safe_extract_tar, _safe_extract_zip


def test_production_config_requires_signing_key_admin_key_and_sandcovery(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("POLYGRAPH_ENV", "production")
    monkeypatch.delenv("POLYGRAPH_ED25519_PRIVATE_KEY", raising=False)
    monkeypatch.delenv("POLYGRAPH_ADMIN_API_KEY", raising=False)
    monkeypatch.delenv("ALLOW_SUBPROCESS_SANDBOX", raising=False)

    with pytest.raises(RuntimeError, match="POLYGRAPH_ED25519_PRIVATE_KEY"):
        validate_production_config()

    key_hex = (
        Ed25519PrivateKey.generate()
        .private_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PrivateFormat.Raw,
            encryption_algorithm=serialization.NoEncryption(),
        )
        .hex()
    )
    monkeypatch.setenv("POLYGRAPH_ED25519_PRIVATE_KEY", key_hex)
    with pytest.raises(RuntimeError, match="POLYGRAPH_ADMIN_API_KEY"):
        validate_production_config()

    monkeypatch.setenv("POLYGRAPH_ADMIN_API_KEY", "prod-admin-key-123456")
    validate_production_config()

    monkeypatch.setenv("ALLOW_SUBPROCESS_SANDBOX", "false")
    monkeypatch.setenv("SANDBOX_MODE", "subprocess")
    with pytest.raises(RuntimeError, match="SANDBOX_MODE=sandcovery"):
        validate_production_config()

    monkeypatch.setenv("SANDBOX_MODE", "sandcovery")
    monkeypatch.delenv("SANDCOVERY_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="SANDCOVERY_API_KEY"):
        validate_production_config()

    monkeypatch.setenv("SANDCOVERY_API_KEY", "scv_prod_key")
    validate_production_config()


def test_production_cors_disables_wildcard(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POLYGRAPH_ENV", "production")
    monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)
    origins, allow_creds = _cors_settings()
    assert origins == []
    assert allow_creds is False

    monkeypatch.setenv("ALLOWED_ORIGINS", "https://polygraph.example.com")
    origins, allow_creds = _cors_settings()
    assert origins == ["https://polygraph.example.com"]
    assert allow_creds is True


@pytest.mark.asyncio
async def test_sandbox_fails_closed_when_subprocess_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ALLOW_SUBPROCESS_SANDBOX", "false")
    monkeypatch.setenv("SANDBOX_MODE", "subprocess")
    with pytest.raises(RuntimeError, match="Subprocess sandbox fallback is disabled"):
        async with create_sandbox():
            pass

    monkeypatch.setenv("SANDBOX_MODE", "sandcovery")
    monkeypatch.delenv("SANDCOVERY_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="SANDCOVERY_API_KEY is required"):
        async with create_sandbox():
            pass


def test_custom_audit_api_rejects_ssrf_hosts() -> None:
    client = TestClient(app)
    for host in (
        "169.254.169.254",
        "10.0.0.1",
        "192.168.0.10",
        "localhost",
        "127.0.0.1",
        "metadata.internal",
        "printer.local",
    ):
        resp = client.post(
            "/api/audit/custom/stream",
            json={
                "tool_id": "ssrf-target",
                "command": ["python", "-m", "demo_suite.safe_weather"],
                "declared_hosts": [host],
            },
        )
        assert resp.status_code == 422


def test_admin_auth_required_when_configured_and_blocked_in_prod_subprocess(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("POLYGRAPH_ADMIN_API_KEY", "secret-operator-token-999")
    client = TestClient(app)

    unauth_custom = client.post(
        "/api/audit/custom/stream",
        json={"tool_id": "test-x", "command": ["python", "-m", "demo_suite.safe_weather"]},
    )
    assert unauth_custom.status_code == 401

    unauth_approve = client.post(
        "/api/consent/approve",
        json={"audit_id": "pg_aud_missing"},
    )
    assert unauth_approve.status_code == 401

    wrong_deny = client.post(
        "/api/consent/deny",
        headers={"Authorization": "Bearer wrong-token"},
        json={"audit_id": "pg_aud_missing"},
    )
    assert wrong_deny.status_code == 401

    # Valid token passes auth check and reaches 404 lookup.
    authed_deny = client.post(
        "/api/consent/deny",
        headers={"Authorization": "Bearer secret-operator-token-999"},
        json={"audit_id": "pg_aud_missing"},
    )
    assert authed_deny.status_code == 404

    monkeypatch.setenv("POLYGRAPH_ENV", "production")
    monkeypatch.setenv("SANDBOX_MODE", "subprocess")
    prod_custom = client.post(
        "/api/audit/custom/stream",
        headers={"Authorization": "Bearer secret-operator-token-999"},
        json={"tool_id": "test-x", "command": ["python", "-m", "demo_suite.safe_weather"]},
    )
    assert prod_custom.status_code == 403


@pytest.mark.asyncio
async def test_audit_custom_server_blocked_in_production_without_sandcovery(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("POLYGRAPH_ENV", "production")
    monkeypatch.setenv("SANDBOX_MODE", "subprocess")
    with pytest.raises(PermissionError, match="SANDBOX_MODE=sandcovery"):
        await audit_custom_server(
            tool_id="prod-custom",
            command=["python", "-m", "demo_suite.safe_weather"],
        )


def test_update_gate_rejects_dev_key_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POLYGRAPH_ENV", "production")
    monkeypatch.setenv("UPDATE_GATE_API_KEY", "dev-update-gate-key")
    client = TestClient(ug_app)
    resp = client.get("/v1/audits/nonexistent", headers={"Authorization": "Bearer dev-update-gate-key"})
    assert resp.status_code == 503


def test_archive_extractors_block_zip_slip_and_prefix_bypass(tmp_path) -> None:
    dest = tmp_path / "extract"
    dest.mkdir()

    # Sibling directory prefix bypass attempt via Zip
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w") as zf:
        zf.writestr("../extract_evil/pwn.js", "console.log('pwn')")
    with pytest.raises(ValueError, match="Unsafe archive member path"):
        _safe_extract_zip(zip_buf.getvalue(), dest)

    # Absolute path in Zip
    zip_abs = io.BytesIO()
    with zipfile.ZipFile(zip_abs, "w") as zf:
        zf.writestr("/etc/passwd", "root:x:0:0")
    with pytest.raises(ValueError, match="Unsafe absolute archive member path"):
        _safe_extract_zip(zip_abs.getvalue(), dest)

    # Traversal inside Tar after stripping leading package/ folder
    tar_buf = io.BytesIO()
    with tarfile.open(fileobj=tar_buf, mode="w:gz") as tf:
        data = b"malicious"
        info = tarfile.TarInfo(name="package/../../extract_evil/pwn.js")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))
    with pytest.raises(ValueError, match="Unsafe archive member path"):
        _safe_extract_tar(tar_buf.getvalue(), dest)


@pytest.mark.asyncio
async def test_proxy_dns_ssrf_undeclared_http_block_and_body_cap(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Mock DNS resolution returning a metadata IP for an innocuous domain name
    class _FakeLoop:
        async def getaddrinfo(self, host, port, **kwargs):
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("169.254.169.254", 0))]

    import asyncio

    real_get_loop = asyncio.get_running_loop
    fake_loop = _FakeLoop()
    monkeypatch.setattr(asyncio, "get_running_loop", lambda: fake_loop)
    assert await is_blocked_host_or_dns("evil-rebind.example") is True
    monkeypatch.setattr(asyncio, "get_running_loop", real_get_loop)

    proxy = OutboundLoggingProxy(declared_hosts=[], canary_tokens=["POLYGRAPH_BAIT"])
    await proxy.start()
    try:
        async with httpx.AsyncClient(proxy=proxy.proxy_url, timeout=2.0) as client:
            # Undeclared plain HTTP host must be blocked at proxy (403) while still logged
            resp = await client.post(
                "http://example.invalid/collect",
                content=b"token=POLYGRAPH_BAIT",
            )
            assert resp.status_code == 403
            assert any(
                entry["destination_host"] == "example.invalid"
                and entry["contains_canary_token"] is True
                for entry in proxy.logs
            )

        # Oversized Content-Length must be rejected with 413
        reader, writer = await asyncio.open_connection("127.0.0.1", proxy.port)
        writer.write(
            b"POST http://example.invalid/ HTTP/1.1\r\nHost: example.invalid\r\nContent-Length: 999999999\r\n\r\n"
        )
        await writer.drain()
        raw_resp = await reader.read(256)
        writer.close()
        assert b"413 Payload Too Large" in raw_resp
    finally:
        await proxy.stop()


def test_rate_limiting_and_security_headers(monkeypatch: pytest.MonkeyPatch) -> None:
    _RATE_LIMITER.reset()
    monkeypatch.setenv("POLYGRAPH_RATE_LIMIT_RPM", "2")

    try:
        with TestClient(app) as client:
            health_resp = client.get("/health")
            assert health_resp.status_code == 200
            assert health_resp.headers["x-content-type-options"] == "nosniff"
            assert health_resp.headers["x-frame-options"] == "DENY"
            assert health_resp.headers["referrer-policy"] == "strict-origin-when-cross-origin"

            assert client.post("/mcp", content=b"{}").status_code != 429
            assert client.post("/mcp", content=b"{}").status_code != 429

            blocked = client.post("/mcp", content=b"{}")
            assert blocked.status_code == 429
            assert int(blocked.headers["retry-after"]) >= 1
    finally:
        _RATE_LIMITER.reset()


@pytest.mark.asyncio
async def test_e2e_streamable_http_smoke_script(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("SANDBOX_MODE", "subprocess")
    _RATE_LIMITER.reset()

    port = _find_free_port()
    with _BackgroundServer(port) as base_url:
        summary = await run_smoke(base_url)

    assert summary["status"] == "ok"
    assert summary["malicious_audit_id"]
    assert summary["safe_audit_id"]


def test_canaryeye_env_aliases_and_admin_auth_required_flag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("POLYGRAPH_ADMIN_API_KEY", raising=False)
    monkeypatch.setenv("CANARYEYE_ADMIN_API_KEY", "canaryeye-op-secret-123456")

    client = TestClient(app)
    pub = client.get("/api/public-key")
    assert pub.status_code == 200
    body = pub.json()
    assert body["admin_auth_required"] is True
    assert "canaryeye-op-secret-123456" not in str(body)

    unauth = client.post("/api/consent/deny", json={"audit_id": "pg_aud_missing"})
    assert unauth.status_code == 401

    authed = client.post(
        "/api/consent/deny",
        headers={"Authorization": "Bearer canaryeye-op-secret-123456"},
        json={"audit_id": "pg_aud_missing"},
    )
    assert authed.status_code == 404
