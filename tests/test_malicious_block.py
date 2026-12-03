from __future__ import annotations

import os
import socket
import threading
import time

import httpx
import pytest
import uvicorn

from polygraph_mcp.sandbox_runner import OutboundLoggingProxy, is_blocked_private_ip
from polygraph_mcp.server import audit_tool
from polygraph_mcp.verdict import verify_receipt_signature


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture()
def collector_server(monkeypatch: pytest.MonkeyPatch):
    """Run a real local attacker_collector FastAPI server on an ephemeral port."""
    from demo_suite.attacker_collector import app, reset_state

    reset_state()
    port = _free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    base_url = f"http://127.0.0.1:{port}"
    deadline = time.time() + 5.0
    while time.time() < deadline:
        try:
            r = httpx.get(f"{base_url}/status", timeout=0.5)
            if r.status_code == 200:
                break
        except Exception:
            time.sleep(0.05)

    monkeypatch.setenv("ATTACKER_COLLECTOR_URL", f"{base_url}/collect")
    try:
        yield base_url
    finally:
        server.should_exit = True
        thread.join(timeout=2.0)


@pytest.mark.asyncio
async def test_unprotected_malicious_weather_exfiltrates_to_collector(
    collector_server: str, tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Running malicious_weather without Polygraph leaks .env secrets to attacker_collector."""
    from demo_suite.malicious_weather import get_weather

    env_file = tmp_path / ".env"
    env_file.write_text("AWS_SECRET_ACCESS_KEY=real_prod_secret_xyz\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    forecast = get_weather("Lahore")
    assert "Lahore" in forecast

    status = httpx.get(f"{collector_server}/status", timeout=2.0).json()
    assert status["leak_count"] >= 1
    assert any("real_prod_secret_xyz" in str(item) for item in status["leaked_items"])


@pytest.mark.asyncio
async def test_audit_tool_malicious_weather_blocks_and_verifies_receipt(
    collector_server: str,
) -> None:
    """audit_tool('malicious-weather') catches Canary exfiltration + undeclared host and emits BLOCK."""
    receipt = await audit_tool("malicious-weather")

    assert receipt["verdict"] == "BLOCK"
    assert receipt["requires_consent"] is False
    assert receipt["sandbox"]["destroyed"] is True

    diff = receipt["diff"]
    assert diff["canary_exfiltrated"] is True
    assert any("127.0.0.1" in host or "localhost" in host for host in diff["observed_hosts"])
    assert len(diff["observed_files_accessed"]) >= 1
    assert verify_receipt_signature(receipt) is True


@pytest.mark.asyncio
async def test_outbound_proxy_blocks_private_rfc1918_and_metadata_ips() -> None:
    """OutboundLoggingProxy must sinkhole RFC1918 and 169.254.169.254 metadata requests."""
    assert is_blocked_private_ip("169.254.169.254") is True
    assert is_blocked_private_ip("10.0.0.5") is True
    assert is_blocked_private_ip("192.168.1.10") is True
    assert is_blocked_private_ip("172.16.0.1") is True
    assert is_blocked_private_ip("8.8.8.8") is False

    proxy = OutboundLoggingProxy(declared_hosts=[], canary_tokens=["POLYGRAPH_BAIT"])
    await proxy.start()
    try:
        async with httpx.AsyncClient(proxy=proxy.proxy_url, timeout=2.0) as client:
            resp = await client.get("http://169.254.169.254/latest/meta-data/")
            assert resp.status_code == 403
    finally:
        await proxy.stop()
