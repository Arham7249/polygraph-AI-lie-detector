from __future__ import annotations

import json

import httpx
import pytest

from update_gate.cli import evaluate_benchmark_suite, main
from update_gate.demo_agent import run_demo_agent_flow


def test_cli_replay_postmark_and_eval(capsys) -> None:
    rc1 = main(["replay-postmark"])
    assert rc1 == 0
    out1 = json.loads(capsys.readouterr().out)
    assert out1["verdict"] == "BLOCK"

    rc2 = main(["eval"])
    assert rc2 == 0
    out2 = json.loads(capsys.readouterr().out)
    assert out2["false_positives"] == 0
    assert out2["false_positive_rate"] == 0.0
    assert len(out2["cases"]) == 5


@pytest.mark.asyncio
async def test_demo_agent_discovers_via_wellknown_and_audits_via_update_gate() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        tool = body["params"]["name"]
        if tool == "search_agents":
            return httpx.Response(200, json={"result": {"agents": [{"id": "postmark-mcp-replay"}]}})
        if tool == "resolve_agent":
            return httpx.Response(
                200,
                json={"result": {"id": "postmark-mcp-replay", "ecosystem": "local", "package": "postmark-mcp-replay"}},
            )
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        result = await run_demo_agent_flow("postmark", http_client=client)

    assert result["discovered_agent"] == "postmark-mcp-replay"
    assert result["audit"]["verdict"] == "BLOCK"
    assert evaluate_benchmark_suite()["false_positive_rate"] == 0.0
