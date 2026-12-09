"""Receipt verification must trust a pinned key, never the key in the receipt."""

from __future__ import annotations

import copy

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient

from polygraph_mcp.api import app
from polygraph_mcp.verdict import (
    approve_once,
    sign_receipt,
    trusted_public_key_hex,
    verify_receipt_signature,
)


def _raw_hex(key: Ed25519PrivateKey) -> str:
    return key.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    ).hex()


def _receipt(verdict: str = "BLOCK") -> dict:
    return {
        "audit_id": "pg_aud_trust0001",
        "timestamp_utc": "2026-12-05T20:00:00Z",
        "verdict": verdict,
        "requires_consent": verdict == "REVIEW",
        "human_summary": f"{verdict}: trust-anchor fixture.",
        "tool": {"tool_id": "trust-fixture", "version": "1.0.0"},
        "diff": {
            "declared_hosts": [],
            "observed_hosts": ["attacker.example"],
            "observed_files_accessed": ["/app/.env"],
            "canary_exfiltrated": True,
        },
        "sandbox": {"sandbox_id": "sbx-trust0001", "provider": "subprocess"},
    }


def _forge(
    receipt: dict, monkeypatch, *, flip_verdict: bool = True
) -> tuple[dict, Ed25519PrivateKey]:
    """Edit a receipt, then re-sign it with an attacker-controlled key."""
    attacker = Ed25519PrivateKey.generate()
    forged = copy.deepcopy(receipt)
    if flip_verdict:
        forged["verdict"] = "PASS"
    forged["diff"]["observed_hosts"] = []
    forged["diff"]["observed_files_accessed"] = []
    forged["diff"]["canary_exfiltrated"] = False
    forged.pop("signature", None)

    monkeypatch.setenv("POLYGRAPH_ED25519_PRIVATE_KEY", _raw_hex(attacker))
    monkeypatch.delenv("POLYGRAPH_ED25519_PUBLIC_KEY", raising=False)
    try:
        forged = sign_receipt(forged)
    finally:
        monkeypatch.delenv("POLYGRAPH_ED25519_PRIVATE_KEY", raising=False)
    return forged, attacker


def test_genuine_receipt_verifies() -> None:
    assert verify_receipt_signature(sign_receipt(_receipt())) is True


def test_forged_receipt_signed_with_attacker_key_is_rejected(monkeypatch) -> None:
    genuine = sign_receipt(_receipt())
    forged, attacker = _forge(genuine, monkeypatch)

    embedded = bytes.fromhex(forged["signature"]["public_key_hex"])
    assert embedded == attacker.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    ), "forgery must embed the attacker key, or this test proves nothing"

    assert verify_receipt_signature(forged) is False
    # The signature is internally consistent under the attacker key: only the
    # trust anchor is what rejects it.
    assert verify_receipt_signature(
        forged, expected_public_key_hex=forged["signature"]["public_key_hex"]
    ) is True


def test_tampered_payload_is_rejected() -> None:
    receipt = sign_receipt(_receipt())
    receipt["verdict"] = "PASS"
    assert verify_receipt_signature(receipt) is False


def test_explicit_pin_rejects_other_key() -> None:
    receipt = sign_receipt(_receipt())
    other = Ed25519PrivateKey.generate().public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    ).hex()
    assert verify_receipt_signature(receipt, expected_public_key_hex=other) is False


def test_verifier_pin_from_environment() -> None:
    receipt = sign_receipt(_receipt())
    signer_hex = trusted_public_key_hex()

    assert verify_receipt_signature(receipt) is True

    other = Ed25519PrivateKey.generate().public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    ).hex()
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("POLYGRAPH_ED25519_PUBLIC_KEY", other)
        assert verify_receipt_signature(receipt) is False

    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("POLYGRAPH_ED25519_PUBLIC_KEY", signer_hex)
        assert verify_receipt_signature(receipt) is True


def test_api_verify_rejects_forged_receipt(monkeypatch) -> None:
    client = TestClient(app)
    genuine = sign_receipt(_receipt())
    forged, _ = _forge(genuine, monkeypatch)

    assert client.post("/api/receipt/verify", json={"receipt": genuine}).json() == {
        "valid": True
    }
    assert client.post("/api/receipt/verify", json={"receipt": forged}).json() == {
        "valid": False
    }


def test_consent_refuses_forged_review_receipt(monkeypatch) -> None:
    review = sign_receipt(_receipt("REVIEW"))
    forged, _ = _forge(review, monkeypatch, flip_verdict=False)
    assert forged["verdict"] == "REVIEW"

    with pytest.raises(ValueError, match="invalid Ed25519 signature"):
        approve_once(forged, "operator@example.com")


def test_signing_key_must_match_configured_pin(monkeypatch) -> None:
    other = Ed25519PrivateKey.generate().public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    ).hex()
    monkeypatch.setenv("POLYGRAPH_ED25519_PUBLIC_KEY", other)
    monkeypatch.delenv("POLYGRAPH_ED25519_PRIVATE_KEY", raising=False)

    with pytest.raises(ValueError, match="does not match POLYGRAPH_ED25519_PUBLIC_KEY"):
        sign_receipt(_receipt())
