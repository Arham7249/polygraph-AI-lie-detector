from __future__ import annotations

import os
import shutil
import sys
import tempfile
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import AsyncIterator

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


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_stripped_env(workdir: str) -> dict[str, str]:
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
    return env


def resolve_command(command: list[str]) -> tuple[str, list[str]]:
    """Resolve the executable and arguments, binding 'python' to sys.executable."""
    if not command:
        raise ValueError("Manifest command must not be empty")
    exe = sys.executable if command[0] in ("python", "python3") else command[0]
    return exe, command[1:]


@asynccontextmanager
async def create_subprocess_sandbox(
    ttl_seconds: int = 60,
) -> AsyncIterator[tuple[SandboxMetadata, str, dict[str, str]]]:
    """Provision an ephemeral subprocess Sandbox and guarantee cleanup in finally."""
    sandbox_id = f"sbx-{uuid.uuid4().hex[:8]}"
    workdir = tempfile.mkdtemp(prefix=f"polygraph_{sandbox_id}_")
    metadata = SandboxMetadata(
        provider="subprocess",
        sandbox_id=sandbox_id,
        ttl_seconds=ttl_seconds,
        created_at=utc_now_iso(),
        destroyed=False,
    )
    env = build_stripped_env(workdir)
    try:
        yield metadata, workdir, env
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
        metadata.destroyed = True
        metadata.destroyed_at = utc_now_iso()
