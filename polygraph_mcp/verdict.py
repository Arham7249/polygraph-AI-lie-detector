from __future__ import annotations

import base64
import hashlib
import json
import os
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from polygraph_mcp.models import DynamicProbeResult, Manifest, VerdictDiff

_EPHEMERAL_PRIVATE_KEY: Ed25519PrivateKey | None = None


def _load_private_key() -> Ed25519PrivateKey:
    """Load configured Ed25519 private key or auto-generate an ephemeral dev keypair."""
    global _EPHEMERAL_PRIVATE_KEY
    raw_key = os.environ.get("POLYGRAPH_ED25519_PRIVATE_KEY", "").strip()
    if raw_key:
        if raw_key.startswith("-----BEGIN"):
            loaded = serialization.load_pem_private_key(
                raw_key.encode("utf-8"), password=None
            )
            if not isinstance(loaded, Ed25519PrivateKey):
                raise ValueError("Configured private key is not an Ed25519 key")
            return loaded
        try:
            key_bytes = bytes.fromhex(raw_key)
        except ValueError:
            key_bytes = base64.b64decode(raw_key)
        return Ed25519PrivateKey.from_private_bytes(key_bytes)

    if _EPHEMERAL_PRIVATE_KEY is None:
        _EPHEMERAL_PRIVATE_KEY = Ed25519PrivateKey.generate()
    return _EPHEMERAL_PRIVATE_KEY


def canonical_json_bytes(payload: dict[str, Any]) -> bytes:
    """Serialize a dictionary to deterministic canonical JSON bytes."""
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def compute_verdict(
    manifest: Manifest, probe_result: DynamicProbeResult
) -> tuple[str, bool, VerdictDiff, str]:
    """Evaluate declared-vs-observed telemetry in strict BLOCK > REVIEW > PASS order."""
    diff = VerdictDiff(
        declared_hosts=list(manifest.declared_hosts),
        observed_hosts=list(probe_result.observed_hosts),
        declared_files=list(manifest.declared_files),
        observed_files_accessed=list(probe_result.observed_files_accessed),
        canary_exfiltrated=probe_result.canary_exfiltrated,
    )

    undeclared_hosts = [
        host
        for host in probe_result.observed_hosts
        if host not in manifest.declared_hosts
    ]
    undeclared_files = [
        path
        for path in probe_result.observed_files_accessed
        if path not in manifest.declared_files
    ]

    if probe_result.canary_exfiltrated or undeclared_files or undeclared_hosts:
        verdict = "BLOCK"
        requires_consent = False
        summary = (
            f"BLOCKED: {manifest.tool_id} violated declared boundaries "
            f"(files={undeclared_files}, hosts={undeclared_hosts}, "
            f"canary_exfiltrated={probe_result.canary_exfiltrated})."
        )
        return verdict, requires_consent, diff, summary

    if probe_result.schema_mismatch:
        verdict = "REVIEW"
        requires_consent = True
        summary = (
            f"REVIEW: {manifest.tool_id} had clean runtime behavior but "
            "runtime tools/list schema differed from the declared Manifest."
        )
        return verdict, requires_consent, diff, summary

    verdict = "PASS"
    requires_consent = False
    summary = (
        f"PASS: {manifest.tool_id} executed cleanly inside the Sandbox with "
        "zero Canary alerts and zero undeclared network or file activity."
    )
    return verdict, requires_consent, diff, summary


def sign_receipt(receipt_body: dict[str, Any]) -> dict[str, Any]:
    """Attach an Ed25519 signature block to a Receipt payload."""
    unsigned = {k: v for k, v in receipt_body.items() if k != "signature"}
    payload_bytes = canonical_json_bytes(unsigned)
    payload_hash = hashlib.sha256(payload_bytes).hexdigest()

    private_key = _load_private_key()
    public_key = private_key.public_key()
    public_key_hex = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    ).hex()
    sig_hex = private_key.sign(payload_bytes).hex()
    key_id = os.environ.get("POLYGRAPH_PUBLIC_KEY_ID", "polygraph-dev-key-01")

    signed = dict(unsigned)
    signed["signature"] = {
        "algorithm": "Ed25519",
        "public_key_id": key_id,
        "public_key_hex": public_key_hex,
        "payload_hash_sha256": payload_hash,
        "sig_hex": sig_hex,
    }
    return signed


def verify_receipt_signature(receipt: dict[str, Any]) -> bool:
    """Verify the Ed25519 signature and SHA-256 payload hash of a Receipt."""
    sig_block = receipt.get("signature")
    if not isinstance(sig_block, dict):
        return False
    if sig_block.get("algorithm") != "Ed25519":
        return False

    try:
        public_key_hex = sig_block["public_key_hex"]
        expected_hash = sig_block["payload_hash_sha256"]
        sig_hex = sig_block["sig_hex"]

        unsigned = {k: v for k, v in receipt.items() if k != "signature"}
        payload_bytes = canonical_json_bytes(unsigned)
        actual_hash = hashlib.sha256(payload_bytes).hexdigest()
        if actual_hash != expected_hash:
            return False

        public_key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key_hex))
        public_key.verify(bytes.fromhex(sig_hex), payload_bytes)
        return True
    except (KeyError, ValueError, TypeError, InvalidSignature):
        return False
