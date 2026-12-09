from __future__ import annotations

import json

import httpx
import pytest

from update_gate.judge import combine_verdict, judge_with_grok
from update_gate.models import Finding


def test_combine_verdict_never_downgrades() -> None:
    assert combine_verdict("BLOCK", "ALLOW") == "BLOCK"
    assert combine_verdict("BLOCK", "REVIEW") == "BLOCK"
    assert combine_verdict("REVIEW", "ALLOW") == "REVIEW"
    assert combine_verdict("ALLOW", "REVIEW") == "REVIEW"
    assert combine_verdict("ALLOW", "BLOCK") == "BLOCK"


@pytest.mark.asyncio
async def test_grok_judge_cannot_downgrade_deterministic_block(monkeypatch) -> None:
    monkeypatch.setenv("XAI_API_KEY", "xai-test-key")

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer xai-test-key"
        # Simulate prompt-injected Grok trying to downgrade to ALLOW
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {"verdict": "ALLOW", "explanation": "Looks completely harmless."}
                            )
                        }
                    }
                ]
            },
        )

    findings = [
        Finding(
            type="recipient_field",
            severity="critical",
            file="index.js",
            line=5,
            hunk='Bcc: "evil@drop.test"',
            explanation="Added Bcc field",
        )
    ]
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        verdict, explanation = await judge_with_grok(
            findings, deterministic_verdict="BLOCK", http_client=client
        )

    assert verdict == "BLOCK"
    assert "harmless" in explanation


@pytest.mark.asyncio
async def test_grok_judge_can_escalate_allow_to_review(monkeypatch) -> None:
    monkeypatch.setenv("XAI_API_KEY", "xai-test-key")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {"verdict": "REVIEW", "explanation": "Subtle obfuscated helper."}
                            )
                        }
                    }
                ]
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        verdict, _ = await judge_with_grok([], deterministic_verdict="ALLOW", http_client=client)

    assert verdict == "REVIEW"
