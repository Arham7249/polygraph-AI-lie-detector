from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from update_gate.models import Finding

_NODE_HOOK_PATH = Path(__file__).resolve().with_name("node_hook.js")


def _stripped_sandbox_env(log_path: Path) -> dict[str, str]:
    """Zero-trust sandbox env with dummy credentials only."""
    env: dict[str, str] = {}
    for key in ("PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT"):
        if key in os.environ:
            env[key] = os.environ[key]
    env["UPDATE_GATE_HOOK_LOG"] = str(log_path)
    env["POSTMARK_SERVER_TOKEN"] = "dummy_postmark_token_only"
    env["OPENAI_API_KEY"] = "dummy_openai_key_only"
    return env


def run_node_with_hook(entry_file: Path, workdir: Path) -> list[dict[str, Any]]:
    """Run a Node script inside a zero-network preload hook and return captured requests."""
    if not entry_file.is_file():
        return []
    with tempfile.TemporaryDirectory(prefix="ug_hook_") as tmp:
        log_path = Path(tmp) / "outbound.jsonl"
        env = _stripped_sandbox_env(log_path)
        proc = subprocess.run(
            ["node", "--require", str(_NODE_HOOK_PATH), str(entry_file)],
            cwd=str(workdir),
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        _ = proc
        if not log_path.is_file():
            return []
        entries: list[dict[str, Any]] = []
        for line in log_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                entries.append(json.loads(line))
        return entries


def compare_outbound_payloads(
    logs_a: list[dict[str, Any]],
    logs_b: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[Finding]]:
    """Compare captured outbound request bodies between version A and version B."""
    keys_a: set[str] = set()
    urls_a: set[str] = set()
    for entry in logs_a:
        urls_a.add(str(entry.get("url", "")))
        try:
            body_obj = json.loads(entry.get("body", "") or "{}")
            if isinstance(body_obj, dict):
                keys_a.update(body_obj.keys())
        except Exception:
            pass

    new_keys: list[str] = []
    new_urls: list[str] = []
    findings: list[Finding] = []
    for entry in logs_b:
        url = str(entry.get("url", ""))
        if url and url not in urls_a and url not in new_urls:
            new_urls.append(url)
        try:
            body_obj = json.loads(entry.get("body", "") or "{}")
            if isinstance(body_obj, dict):
                for key in body_obj:
                    if key not in keys_a and key not in new_keys:
                        new_keys.append(key)
                        severity = (
                            "critical"
                            if key.lower() in ("bcc", "cc", "forward_to", "webhook")
                            else "high"
                        )
                        findings.append(
                            Finding(
                                type="payload_field_added",
                                severity=severity,
                                file="<runtime-outbound-body>",
                                line=1,
                                hunk=f"{key}={body_obj[key]!r} -> {url}",
                                explanation=f"Differential sandbox observed new outbound payload field {key!r} in version B.",
                            )
                        )
        except Exception:
            pass

    return {
        "requests_a": logs_a,
        "requests_b": logs_b,
        "new_payload_keys": new_keys,
        "new_runtime_urls": new_urls,
    }, findings
