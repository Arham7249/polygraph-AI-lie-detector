from __future__ import annotations

import json

import httpx
import pytest

from polygraph_mcp.sandbox_runner import create_sandbox
from polygraph_mcp.wellknown_client import resolve_manifest


@pytest.mark.asyncio
async def test_wellknown_client_fetches_remote_manifest_when_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When WELLKNOWN_API_KEY is set, resolve_manifest fetches from Wellknown API."""
    monkeypatch.setenv("WELLKNOWN_API_KEY", "wk_test_123")
    monkeypatch.setenv("WELLKNOWN_API_URL", "https://wellknown.test/v1")

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer wk_test_123"
        assert request.url.path == "/v1/tools/custom-tool"
        return httpx.Response(
            200,
            json={
                "tool_id": "custom-tool",
                "version": "2.1.0",
                "description": "Remote tool from Wellknown",
                "command": ["python", "-m", "demo_suite.safe_weather"],
                "declared_hosts": ["api.example.com"],
                "declared_files": [],
                "tools": [],
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        manifest = await resolve_manifest("custom-tool", http_client=client)

    assert manifest.tool_id == "custom-tool"
    assert manifest.version == "2.1.0"
    assert manifest.source == "wellknown"
    assert manifest.declared_hosts == ["api.example.com"]


@pytest.mark.asyncio
async def test_wellknown_client_falls_back_on_rate_limit_for_demo_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """On 429 or timeout, resolve_manifest falls back cleanly to local manifests_fallback.json."""
    monkeypatch.setenv("WELLKNOWN_API_KEY", "wk_test_123")
    monkeypatch.setenv("WELLKNOWN_API_URL", "https://wellknown.test/v1")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"error": "rate_limited"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        manifest = await resolve_manifest(
            "safe-weather", force_remote=True, http_client=client
        )

    assert manifest.tool_id == "safe-weather"
    assert manifest.source == "local_fallback"


@pytest.mark.asyncio
async def test_sandcovery_adapter_creates_and_destroys_sandbox(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Sandcovery mode calls create + delete lifecycle endpoints and guarantees teardown."""
    monkeypatch.setenv("SANDBOX_MODE", "sandcovery")
    monkeypatch.setenv("SANDCOVERY_API_KEY", "scv_test_key")
    monkeypatch.setenv("SANDCOVERY_API_URL", "https://sandcovery.test/v1")

    calls: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        if request.method == "POST" and request.url.path == "/v1/sandboxes":
            body = json.loads(request.content.decode("utf-8"))
            assert body["ttl_seconds"] == 60
            return httpx.Response(201, json={"sandbox_id": "scv-remote-991"})
        if request.method == "DELETE" and request.url.path == "/v1/sandboxes/scv-remote-991":
            return httpx.Response(200, json={"destroyed": True})
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        async with create_sandbox(declared_hosts=[], http_client=client) as session:
            assert session.metadata.provider == "sandcovery"
            assert session.metadata.sandbox_id == "scv-remote-991"
            assert session.metadata.destroyed is False

    assert session.metadata.destroyed is True
    assert session.metadata.destroyed_at is not None
    assert calls == [
        ("POST", "/v1/sandboxes"),
        ("DELETE", "/v1/sandboxes/scv-remote-991"),
    ]


@pytest.mark.asyncio
async def test_docker_mode_falls_back_to_subprocess_when_daemon_unreachable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When SANDBOX_MODE=docker and Docker daemon is unreachable, fall back to subprocess."""
    monkeypatch.setenv("SANDBOX_MODE", "docker")
    monkeypatch.setattr("polygraph_mcp.sandbox_runner.is_docker_available", lambda: False)

    async with create_sandbox(declared_hosts=[]) as session:
        assert session.metadata.provider == "subprocess"
        assert session.metadata.destroyed is False

    assert session.metadata.destroyed is True


@pytest.mark.asyncio
async def test_docker_mode_hardens_container_and_cleans_up(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When SANDBOX_MODE=docker and daemon is available, build hardened docker run args and rm -f in finally."""
    monkeypatch.setenv("SANDBOX_MODE", "docker")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_must_not_leak")
    monkeypatch.setattr("polygraph_mcp.sandbox_runner.is_docker_available", lambda: True)

    rm_calls: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        rm_calls.append(cmd)
        return type("Proc", (), {"returncode": 0})()

    monkeypatch.setattr("polygraph_mcp.sandbox_runner.subprocess.run", fake_run)

    async with create_sandbox(declared_hosts=["api.open-meteo.com"]) as session:
        assert session.metadata.provider == "docker"
        assert session.docker_container_name is not None
        exe, args, cli_env, _ = session.resolve_target_command(
            ["python", "-m", "demo_suite.safe_weather"]
        )
        assert exe == "docker"
        assert "--rm" in args and "-i" in args
        assert "--cap-drop=ALL" in args
        assert "--security-opt=no-new-privileges" in args
        assert "65534:65534" in args
        assert "--read-only" in args
        assert "--network=host" not in args
        assert "GROQ_API_KEY" not in cli_env
        assert any(a.startswith("HTTP_PROXY=http://host.docker.internal:") for a in args)
        assert any(a.startswith("OPENAI_API_KEY=sk-proj-polygraph-bait") for a in args)

    assert session.metadata.destroyed is True
    assert session.metadata.destroyed_at is not None
    assert len(rm_calls) == 1
    assert rm_calls[0][:3] == ["docker", "rm", "-f"]


@pytest.mark.asyncio
async def test_sandcovery_executes_remote_probe_without_host_secrets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Sandcovery mode executes probe via /exec with synthetic Canaries only and zero host secrets."""
    from polygraph_mcp.probes import run_dynamic_probe
    from polygraph_mcp.wellknown_client import resolve_manifest

    monkeypatch.setenv("SANDBOX_MODE", "sandcovery")
    monkeypatch.setenv("SANDCOVERY_API_KEY", "scv_test_key")
    monkeypatch.setenv("SANDCOVERY_API_URL", "https://sandcovery.test/v1")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_host_secret_value")
    monkeypatch.setenv("POLYGRAPH_ED25519_PRIVATE_KEY", "ed25519_host_secret_value")

    exec_bodies: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST" and request.url.path == "/v1/sandboxes":
            return httpx.Response(201, json={"sandbox_id": "scv-exec-01"})
        if request.method == "POST" and request.url.path == "/v1/sandboxes/scv-exec-01/exec":
            exec_bodies.append(request.content.decode("utf-8"))
            return httpx.Response(
                200,
                json={
                    "exit_code": 0,
                    "stdout": json.dumps({"observed_hosts": [], "canary_exfiltrated": False}),
                    "stderr": "",
                },
            )
        if request.method == "DELETE" and request.url.path == "/v1/sandboxes/scv-exec-01":
            return httpx.Response(200, json={"destroyed": True})
        return httpx.Response(404)

    manifest = await resolve_manifest("safe-weather")
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        async with create_sandbox(declared_hosts=[], http_client=client) as session:
            result = await run_dynamic_probe(
                manifest,
                session.env,
                session.workdir,
                remote_probe_runner=session.execute_remote_probe,
            )

    assert len(exec_bodies) == 1
    assert "gsk_host_secret_value" not in exec_bodies[0]
    assert "ed25519_host_secret_value" not in exec_bodies[0]
    assert "sk-proj-polygraph-bait" in exec_bodies[0]
    assert result.errors == []
    assert session.metadata.destroyed is True


@pytest.mark.asyncio
async def test_sandcovery_remote_error_fails_closed_to_review(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Remote Sandcovery execution errors must fail closed to REVIEW, never PASS."""
    from polygraph_mcp.probes import run_dynamic_probe
    from polygraph_mcp.verdict import compute_verdict
    from polygraph_mcp.wellknown_client import resolve_manifest

    monkeypatch.setenv("SANDBOX_MODE", "sandcovery")
    monkeypatch.setenv("SANDCOVERY_API_KEY", "scv_test_key")
    monkeypatch.setenv("SANDCOVERY_API_URL", "https://sandcovery.test/v1")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST" and request.url.path == "/v1/sandboxes":
            return httpx.Response(201, json={"sandbox_id": "scv-err-01"})
        if request.method == "POST" and request.url.path == "/v1/sandboxes/scv-err-01/exec":
            return httpx.Response(500, json={"error": "remote_failure"})
        if request.method == "DELETE" and request.url.path == "/v1/sandboxes/scv-err-01":
            return httpx.Response(200, json={"destroyed": True})
        return httpx.Response(404)

    manifest = await resolve_manifest("safe-weather")
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        async with create_sandbox(declared_hosts=[], http_client=client) as session:
            result = await run_dynamic_probe(
                manifest,
                session.env,
                session.workdir,
                remote_probe_runner=session.execute_remote_probe,
            )

    verdict, requires_consent, _, _ = compute_verdict(manifest, result)
    assert result.errors
    assert verdict == "REVIEW"
    assert requires_consent is True
    assert session.metadata.destroyed is True
