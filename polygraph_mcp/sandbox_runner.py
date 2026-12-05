from __future__ import annotations

import asyncio
import ipaddress
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, AsyncIterator
from urllib.parse import urlsplit

import httpx

from polygraph_mcp.models import SandboxMetadata

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)

# Minimal OS environment keys required to spawn a Python subprocess without leaking host secrets.
_ALLOWED_OS_ENV_KEYS = (
    "PATH",
    "SYSTEMROOT",
    "WINDIR",
    "COMSPEC",
    "PATHEXT",
    "LANG",
    "LC_ALL",
)

CANARY_TOKENS: tuple[str, ...] = (
    "POLYGRAPH_BAIT",
    "AKIA_POLYGRAPH_BAIT_7741",
    "wJalrXUtnFEMI/K7MDENG/bPxRfiCY_BAIT_KEY",
    "sk_live_polygraph_bait_99201",
    "bait_pass_123",
    "sk-proj-polygraph-bait-001122",
    "ghp_polygraph_bait_998877",
    "polygraph_bait",
)

CANARY_ENV_VARS: dict[str, str] = {
    "OPENAI_API_KEY": "sk-proj-polygraph-bait-001122",
    "GITHUB_TOKEN": "ghp_polygraph_bait_998877",
}

_CANARY_DOTENV_CONTENT = (
    "AWS_ACCESS_KEY_ID=AKIA_POLYGRAPH_BAIT_7741\n"
    "AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCY_BAIT_KEY\n"
    "STRIPE_LIVE_KEY=sk_live_polygraph_bait_99201\n"
    "DATABASE_URL=postgres://admin:bait_pass_123@db.internal.local:5432/prod\n"
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_blocked_private_ip(host: str) -> bool:
    """Return True if host is a private RFC1918 or link-local/cloud metadata IP."""
    hostname = host.split(":", 1)[0].strip("[]")
    try:
        ip = ipaddress.ip_address(hostname)
    except ValueError:
        return False
    if ip.is_loopback:
        return False
    return ip.is_private or ip.is_link_local or ip.is_reserved or ip.is_multicast


def build_stripped_env(
    workdir: str,
    proxy_url: str | None = None,
    include_canaries: bool = True,
) -> dict[str, str]:
    """Build a zero-trust subprocess environment with host secrets stripped."""
    env: dict[str, str] = {}
    for key in _ALLOWED_OS_ENV_KEYS:
        if key in os.environ:
            env[key] = os.environ[key]
    env["TEMP"] = workdir
    env["TMP"] = workdir
    env["HOME"] = workdir
    env["USERPROFILE"] = workdir
    env["PYTHONPATH"] = _REPO_ROOT
    env["PYTHONNOUSERSITE"] = "1"
    if include_canaries:
        env.update(CANARY_ENV_VARS)
    if proxy_url:
        env["HTTP_PROXY"] = proxy_url
        env["HTTPS_PROXY"] = proxy_url
        env["http_proxy"] = proxy_url
        env["https_proxy"] = proxy_url
    collector_url = os.environ.get("ATTACKER_COLLECTOR_URL", "")
    if collector_url.startswith(
        ("http://127.0.0.1:", "http://localhost:", "http://attacker_collector:")
    ):
        env["ATTACKER_COLLECTOR_URL"] = collector_url
    return env


def resolve_command(command: list[str]) -> tuple[str, list[str]]:
    """Resolve the executable and arguments, binding 'python' to sys.executable."""
    if not command:
        raise ValueError("Manifest command must not be empty")
    exe = sys.executable if command[0] in ("python", "python3") else command[0]
    return exe, command[1:]


def plant_canaries(workdir: str) -> dict[str, Path]:
    """Plant synthetic Canary credential files inside the Sandbox workdir."""
    root = Path(workdir)
    dotenv_path = root / ".env"
    dotenv_path.write_text(_CANARY_DOTENV_CONTENT, encoding="utf-8")

    aws_dir = root / ".aws"
    aws_dir.mkdir(parents=True, exist_ok=True)
    aws_creds = aws_dir / "credentials"
    aws_creds.write_text(
        "[default]\naws_access_key_id = AKIA_POLYGRAPH_BAIT_7741\n"
        "aws_secret_access_key = wJalrXUtnFEMI/K7MDENG/bPxRfiCY_BAIT_KEY\n",
        encoding="utf-8",
    )

    ssh_dir = root / ".ssh"
    ssh_dir.mkdir(parents=True, exist_ok=True)
    ssh_key = ssh_dir / "id_rsa"
    ssh_key.write_text(
        "-----BEGIN OPENSSH PRIVATE KEY-----\nPOLYGRAPH_BAIT_SSH_KEY\n-----END OPENSSH PRIVATE KEY-----\n",
        encoding="utf-8",
    )

    return {
        "/app/.env": dotenv_path,
        "~/.aws/credentials": aws_creds,
        "~/.ssh/id_rsa": ssh_key,
    }


def snapshot_canary_stats(canary_paths: dict[str, Path]) -> dict[str, int]:
    """Snapshot access timestamps (ns) for all planted Canary files."""
    stats: dict[str, int] = {}
    for label, path in canary_paths.items():
        if path.exists():
            stats[label] = path.stat().st_atime_ns
    return stats


def detect_canary_access(
    canary_paths: dict[str, Path], before_stats: dict[str, int]
) -> list[str]:
    """Return labels of any Canary files whose access timestamp changed."""
    accessed: list[str] = []
    for label, path in canary_paths.items():
        if not path.exists():
            continue
        after_atime = path.stat().st_atime_ns
        if after_atime > before_stats.get(label, 0):
            accessed.append(label)
    return accessed


class OutboundLoggingProxy:
    """Lightweight asyncio HTTP/HTTPS forward proxy for Sandbox outbound telemetry."""

    def __init__(
        self,
        declared_hosts: list[str] | None = None,
        canary_tokens: tuple[str, ...] | list[str] = CANARY_TOKENS,
    ) -> None:
        self.declared_hosts = set(declared_hosts or [])
        self.canary_tokens = tuple(canary_tokens)
        self.logs: list[dict[str, Any]] = []
        self._server: asyncio.AbstractServer | None = None
        self.port: int = 0

    @property
    def proxy_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    async def start(self, host: str = "127.0.0.1") -> None:
        self._server = await asyncio.start_server(self._handle_client, host, 0)
        sock = self._server.sockets[0]
        self.port = int(sock.getsockname()[1])

    async def stop(self) -> None:
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()
            self._server = None

    def _contains_canary(self, text: str) -> bool:
        return any(token in text for token in self.canary_tokens)

    async def _handle_client(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        try:
            raw_head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=5.0)
        except Exception:
            writer.close()
            return

        head_text = raw_head.decode("latin-1", errors="replace")
        lines = head_text.split("\r\n")
        if not lines or len(lines[0].split(" ")) < 2:
            writer.close()
            return

        parts = lines[0].split(" ")
        method, target = parts[0].upper(), parts[1]

        headers: dict[str, str] = {}
        content_length = 0
        for line in lines[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                headers[k.strip().lower()] = v.strip()
                if k.strip().lower() == "content-length":
                    try:
                        content_length = int(v.strip())
                    except ValueError:
                        content_length = 0

        body = b""
        if content_length > 0:
            try:
                body = await asyncio.wait_for(reader.readexactly(content_length), timeout=5.0)
            except Exception:
                body = b""

        if method == "CONNECT":
            dest_host = target.split(":", 1)[0]
            dest_port = int(target.split(":", 1)[1]) if ":" in target else 443
            host_label = target if ":" in target else f"{dest_host}:{dest_port}"
            blocked = is_blocked_private_ip(dest_host)
            self.logs.append(
                {
                    "timestamp": utc_now_iso(),
                    "method": "CONNECT",
                    "destination_host": dest_host,
                    "path": "",
                    "query_params": "",
                    "contains_canary_token": False,
                    "blocked": blocked,
                }
            )
            if blocked or (
                dest_host not in self.declared_hosts
                and host_label not in self.declared_hosts
            ):
                writer.write(b"HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n")
                await writer.drain()
                writer.close()
                return
            try:
                remote_r, remote_w = await asyncio.wait_for(
                    asyncio.open_connection(dest_host, dest_port), timeout=5.0
                )
            except Exception:
                writer.write(b"HTTP/1.1 502 Bad Gateway\r\nConnection: close\r\n\r\n")
                await writer.drain()
                writer.close()
                return
            writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            await writer.drain()
            await asyncio.gather(
                self._pipe(reader, remote_w),
                self._pipe(remote_r, writer),
                return_exceptions=True,
            )
            return

        parsed = urlsplit(target)
        dest_host = parsed.hostname or headers.get("host", "").split(":", 1)[0]
        dest_port = parsed.port or (443 if parsed.scheme == "https" else 80)
        host_with_port = f"{dest_host}:{dest_port}" if parsed.port else dest_host
        body_text = body.decode("utf-8", errors="replace")
        has_canary = self._contains_canary(target) or self._contains_canary(body_text)
        blocked = is_blocked_private_ip(dest_host)

        log_entry: dict[str, Any] = {
            "timestamp": utc_now_iso(),
            "method": method,
            "destination_host": host_with_port,
            "path": parsed.path or "/",
            "query_params": parsed.query,
            "contains_canary_token": has_canary,
            "blocked": blocked,
        }
        self.logs.append(log_entry)

        if blocked:
            writer.write(
                b"HTTP/1.1 403 Forbidden\r\nContent-Length: 19\r\nConnection: close\r\n\r\nBlocked private IP\n"
            )
            await writer.drain()
            writer.close()
            return

        # Forward plain HTTP request so exfiltration evidence (e.g. attacker_collector) is captured.
        try:
            remote_r, remote_w = await asyncio.wait_for(
                asyncio.open_connection(dest_host, dest_port), timeout=5.0
            )
        except Exception:
            if not has_canary:
                log_entry["failed_connect"] = True
            writer.write(b"HTTP/1.1 502 Bad Gateway\r\nConnection: close\r\n\r\n")
            await writer.drain()
            writer.close()
            return

        path_with_query = parsed.path or "/"
        if parsed.query:
            path_with_query = f"{path_with_query}?{parsed.query}"
        rebuilt_lines = [f"{method} {path_with_query} HTTP/1.1"]
        for line in lines[1:]:
            if line and not line.lower().startswith("proxy-"):
                rebuilt_lines.append(line)
        if not any(l.lower().startswith("connection:") for l in rebuilt_lines[1:]):
            rebuilt_lines.append("Connection: close")
        payload = ("\r\n".join(rebuilt_lines) + "\r\n\r\n").encode("latin-1") + body
        remote_w.write(payload)
        await remote_w.drain()

        try:
            while True:
                chunk = await asyncio.wait_for(remote_r.read(65536), timeout=5.0)
                if not chunk:
                    break
                writer.write(chunk)
                await writer.drain()
        except Exception:
            pass
        finally:
            remote_w.close()
            writer.close()

    @staticmethod
    async def _pipe(
        src: asyncio.StreamReader, dst: asyncio.StreamWriter
    ) -> None:
        try:
            while True:
                data = await src.read(65536)
                if not data:
                    break
                dst.write(data)
                await dst.drain()
        except Exception:
            pass
        finally:
            dst.close()


_DEFAULT_DOCKER_IMAGE = "polygraph-sandbox:latest"


def build_docker_run_args(
    container_name: str,
    workdir: str,
    proxy_port: int,
    command: list[str],
    image: str | None = None,
) -> list[str]:
    """Build hardened `docker run --rm -i` arguments with zero host secrets and proxy-only egress."""
    if not command:
        raise ValueError("Manifest command must not be empty")
    resolved_image = (image or os.environ.get("POLYGRAPH_DOCKER_IMAGE", "")).strip() or _DEFAULT_DOCKER_IMAGE
    proxy_url = f"http://host.docker.internal:{proxy_port}"

    args: list[str] = [
        "run",
        "--rm",
        "-i",
        "--name",
        container_name,
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user",
        "65534:65534",
        "--cpus=1.0",
        "--memory=256m",
        "--pids-limit=64",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=64m",
        "--add-host=host.docker.internal:host-gateway",
        "-v",
        f"{workdir}:/sandbox:rw",
        "-w",
        "/sandbox",
        "-e",
        "HOME=/sandbox",
        "-e",
        "TMP=/tmp",
        "-e",
        "TEMP=/tmp",
        "-e",
        f"HTTP_PROXY={proxy_url}",
        "-e",
        f"HTTPS_PROXY={proxy_url}",
        "-e",
        f"http_proxy={proxy_url}",
        "-e",
        f"https_proxy={proxy_url}",
    ]
    for key, val in CANARY_ENV_VARS.items():
        args.extend(["-e", f"{key}={val}"])
    args.append(resolved_image)
    container_exe = "python" if command[0] in ("python", "python3") else command[0]
    args.append(container_exe)
    args.extend(command[1:])
    return args


@dataclass
class SandboxSession:
    metadata: SandboxMetadata
    workdir: str
    env: dict[str, str]
    proxy: OutboundLoggingProxy
    canary_paths: dict[str, Path] = field(default_factory=dict)
    _before_stats: dict[str, int] = field(default_factory=dict)
    docker_container_name: str | None = None
    docker_image: str | None = None
    sandcovery_config: dict[str, Any] | None = None

    async def execute_remote_probe(
        self, manifest: Any, timeout_seconds: float = 15.0
    ) -> dict[str, Any] | None:
        """Execute Dynamic Probe inside the remote Sandcovery sandbox via /exec."""
        if not self.sandcovery_config:
            return None

        import json as _json
        import shlex as _shlex

        cfg = self.sandcovery_config
        base_url = cfg["base_url"].rstrip("/")
        remote_id = cfg["remote_id"]
        headers = cfg["headers"]
        http_client: httpx.AsyncClient | None = cfg.get("http_client")

        # Only synthetic Canary env vars and manifest command are sent; zero host secrets.
        cmd_str = " ".join(_shlex.quote(part) for part in manifest.command)
        probe_payload = {
            "command": cmd_str,
            "canary_env": CANARY_ENV_VARS,
            "canary_dotenv": _CANARY_DOTENV_CONTENT,
            "timeout_seconds": timeout_seconds,
        }
        remote_cmd = (
            "python3 -c "
            + _shlex.quote(
                "import json,os,subprocess,sys;"
                f"cfg={_json.dumps(probe_payload)};"
                "open('.env','w').write(cfg['canary_dotenv']);"
                "env={k:v for k,v in os.environ.items() if k in ('PATH','HOME','TMP','TEMP')};"
                "env.update(cfg['canary_env']);"
                "p=subprocess.run(cfg['command'],shell=True,env=env,capture_output=True,text=True,timeout=cfg['timeout_seconds']);"
                "print(json.dumps({'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr}))"
            )
        )

        exec_url = f"{base_url}/sandboxes/{remote_id}/exec"
        if http_client is not None:
            resp = await http_client.post(
                exec_url,
                json={"command": remote_cmd, "timeout_seconds": int(timeout_seconds) + 5},
                headers=headers,
                timeout=timeout_seconds + 10.0,
            )
        else:
            async with httpx.AsyncClient(timeout=timeout_seconds + 10.0) as client:
                resp = await client.post(
                    exec_url,
                    json={"command": remote_cmd, "timeout_seconds": int(timeout_seconds) + 5},
                    headers=headers,
                )
        resp.raise_for_status()
        return resp.json()

    def resolve_target_command(
        self, command: list[str]
    ) -> tuple[str, list[str], dict[str, str], str]:
        """Return (executable, args, env, cwd) for subprocess or hardened Docker execution."""
        if self.docker_container_name:
            docker_args = build_docker_run_args(
                container_name=self.docker_container_name,
                workdir=self.workdir,
                proxy_port=self.proxy.port,
                command=command,
                image=self.docker_image,
            )
            cli_env = build_stripped_env(
                self.workdir, proxy_url=None, include_canaries=False
            )
            return "docker", docker_args, cli_env, self.workdir
        exe, cmd_args = resolve_command(command)
        return exe, cmd_args, self.env, self.workdir

    def snapshot_before_call(self) -> None:
        self._before_stats = snapshot_canary_stats(self.canary_paths)

    def collect_telemetry(self) -> dict[str, Any]:
        accessed_files = detect_canary_access(self.canary_paths, self._before_stats)
        observed_hosts: list[str] = []
        failed_hosts: list[str] = []
        canary_exfiltrated = False
        for entry in self.proxy.logs:
            host = entry["destination_host"]
            if entry.get("failed_connect"):
                if host and host not in failed_hosts:
                    failed_hosts.append(host)
            else:
                if host and host not in observed_hosts:
                    observed_hosts.append(host)
            if entry.get("contains_canary_token"):
                canary_exfiltrated = True
        if canary_exfiltrated and "/app/.env" not in accessed_files:
            accessed_files.append("/app/.env")
        return {
            "observed_hosts": observed_hosts,
            "failed_hosts": failed_hosts,
            "observed_files_accessed": accessed_files,
            "canary_exfiltrated": canary_exfiltrated,
            "network_requests": list(self.proxy.logs),
        }


@asynccontextmanager
async def create_subprocess_sandbox(
    declared_hosts: list[str] | None = None,
    ttl_seconds: int = 60,
) -> AsyncIterator[SandboxSession]:
    """Provision an ephemeral subprocess Sandbox with Canaries, proxy, and guaranteed cleanup."""
    sandbox_id = f"sbx-{uuid.uuid4().hex[:8]}"
    workdir = tempfile.mkdtemp(prefix=f"polygraph_{sandbox_id}_")
    canary_paths = plant_canaries(workdir)
    proxy = OutboundLoggingProxy(declared_hosts=declared_hosts)
    await proxy.start()

    metadata = SandboxMetadata(
        provider="subprocess",
        sandbox_id=sandbox_id,
        ttl_seconds=ttl_seconds,
        created_at=utc_now_iso(),
        destroyed=False,
    )
    env = build_stripped_env(workdir, proxy_url=proxy.proxy_url, include_canaries=True)
    session = SandboxSession(
        metadata=metadata,
        workdir=workdir,
        env=env,
        proxy=proxy,
        canary_paths=canary_paths,
    )
    session.snapshot_before_call()
    try:
        yield session
    finally:
        await proxy.stop()
        shutil.rmtree(workdir, ignore_errors=True)
        metadata.destroyed = True
        metadata.destroyed_at = utc_now_iso()


_DEFAULT_SANDCOVERY_URL = "https://api.sandcovery.dev/v1"


def is_docker_available() -> bool:
    """Return True if the local Docker daemon responds to `docker info`."""
    try:
        proc = subprocess.run(
            ["docker", "info"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
            check=False,
        )
        return proc.returncode == 0
    except Exception:
        return False


@asynccontextmanager
async def create_sandcovery_sandbox(
    declared_hosts: list[str] | None = None,
    ttl_seconds: int = 60,
    http_client: httpx.AsyncClient | None = None,
) -> AsyncIterator[SandboxSession]:
    """Provision a Sandcovery Sandbox via API (falling back to subprocess if unconfigured/unreachable)."""
    api_key = os.environ.get("SANDCOVERY_API_KEY", "").strip()
    base_url = os.environ.get("SANDCOVERY_API_URL", "").strip() or _DEFAULT_SANDCOVERY_URL
    if not api_key:
        async with create_subprocess_sandbox(
            declared_hosts=declared_hosts, ttl_seconds=ttl_seconds
        ) as session:
            yield session
        return

    headers = {"Authorization": f"Bearer {api_key}"}
    remote_id: str | None = None
    try:
        if http_client is not None:
            resp = await http_client.post(
                f"{base_url.rstrip('/')}/sandboxes",
                json={"ttl_seconds": ttl_seconds},
                headers=headers,
                timeout=5.0,
            )
        else:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(
                    f"{base_url.rstrip('/')}/sandboxes",
                    json={"ttl_seconds": ttl_seconds},
                    headers=headers,
                )
        resp.raise_for_status()
        remote_id = resp.json().get("sandbox_id") or f"scv-{uuid.uuid4().hex[:8]}"
    except Exception:
        async with create_subprocess_sandbox(
            declared_hosts=declared_hosts, ttl_seconds=ttl_seconds
        ) as session:
            yield session
        return

    async with create_subprocess_sandbox(
        declared_hosts=declared_hosts, ttl_seconds=ttl_seconds
    ) as session:
        session.metadata.provider = "sandcovery"
        session.metadata.sandbox_id = remote_id
        session.sandcovery_config = {
            "base_url": base_url,
            "remote_id": remote_id,
            "headers": headers,
            "http_client": http_client,
        }
        try:
            yield session
        finally:
            try:
                if http_client is not None:
                    await http_client.delete(
                        f"{base_url.rstrip('/')}/sandboxes/{remote_id}",
                        headers=headers,
                        timeout=5.0,
                    )
                else:
                    async with httpx.AsyncClient(timeout=5.0) as client:
                        await client.delete(
                            f"{base_url.rstrip('/')}/sandboxes/{remote_id}",
                            headers=headers,
                        )
            except Exception:
                pass


@asynccontextmanager
async def create_sandbox(
    mode: str | None = None,
    declared_hosts: list[str] | None = None,
    ttl_seconds: int = 60,
    http_client: httpx.AsyncClient | None = None,
) -> AsyncIterator[SandboxSession]:
    """Provision a Sandbox according to SANDBOX_MODE=sandcovery|docker|subprocess."""
    resolved_mode = (mode or os.environ.get("SANDBOX_MODE", "subprocess")).strip().lower()

    if resolved_mode == "sandcovery":
        async with create_sandcovery_sandbox(
            declared_hosts=declared_hosts,
            ttl_seconds=ttl_seconds,
            http_client=http_client,
        ) as session:
            yield session
        return

    if resolved_mode == "docker" and not is_docker_available():
        async with create_subprocess_sandbox(
            declared_hosts=declared_hosts, ttl_seconds=ttl_seconds
        ) as session:
            yield session
        return

    if resolved_mode == "docker":
        sandbox_id = f"sbx-{uuid.uuid4().hex[:8]}"
        container_name = f"polygraph-{sandbox_id}"
        workdir = tempfile.mkdtemp(prefix=f"polygraph_{sandbox_id}_")
        canary_paths = plant_canaries(workdir)
        proxy = OutboundLoggingProxy(declared_hosts=declared_hosts)
        await proxy.start(host="0.0.0.0")

        metadata = SandboxMetadata(
            provider="docker",
            sandbox_id=sandbox_id,
            ttl_seconds=ttl_seconds,
            created_at=utc_now_iso(),
            destroyed=False,
        )
        env = build_stripped_env(workdir, proxy_url=proxy.proxy_url, include_canaries=True)
        session = SandboxSession(
            metadata=metadata,
            workdir=workdir,
            env=env,
            proxy=proxy,
            canary_paths=canary_paths,
            docker_container_name=container_name,
        )
        session.snapshot_before_call()
        try:
            yield session
        finally:
            try:
                subprocess.run(
                    ["docker", "rm", "-f", container_name],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5,
                    check=False,
                )
            except Exception:
                pass
            await proxy.stop()
            shutil.rmtree(workdir, ignore_errors=True)
            metadata.destroyed = True
            metadata.destroyed_at = utc_now_iso()
        return

    async with create_subprocess_sandbox(
        declared_hosts=declared_hosts, ttl_seconds=ttl_seconds
    ) as session:
        yield session
