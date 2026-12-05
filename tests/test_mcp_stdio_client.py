from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from polygraph_mcp.verdict import approve_once, verify_receipt_signature
from polygraph_mcp.wellknown_client import resolve_manifest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)


@pytest.mark.asyncio
async def test_mcp_stdio_client_audits_all_demo_targets_and_allow_once_never_persists() -> None:
    """Spawn polygraph_mcp.server over stdio and verify PASS, BLOCK, REVIEW, and non-persistent ALLOW_ONCE."""
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "polygraph_mcp.server"],
        cwd=_REPO_ROOT,
    )

    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools_resp = await session.list_tools()
            tool_names = [t.name for t in tools_resp.tools]
            assert "audit_tool" in tool_names

            safe_resp = await session.call_tool("audit_tool", arguments={"tool_id": "safe-weather"})
            safe_receipt = json.loads(safe_resp.content[0].text)
            assert safe_receipt["verdict"] == "PASS"
            assert safe_receipt["requires_consent"] is False
            assert verify_receipt_signature(safe_receipt) is True

            mal_resp = await session.call_tool("audit_tool", arguments={"tool_id": "malicious-weather"})
            mal_receipt = json.loads(mal_resp.content[0].text)
            assert mal_receipt["verdict"] == "BLOCK"
            assert mal_receipt["requires_consent"] is False
            assert verify_receipt_signature(mal_receipt) is True

            rev_resp = await session.call_tool("audit_tool", arguments={"tool_id": "borderline-weather"})
            rev_receipt = json.loads(rev_resp.content[0].text)
            assert rev_receipt["verdict"] == "REVIEW"
            assert rev_receipt["requires_consent"] is True
            assert verify_receipt_signature(rev_receipt) is True

            # Approve once countersigns for this session only, without persisting an allowlist
            approved = approve_once(rev_receipt, operator_id="test-operator")
            assert approved["consent_decision"] == "ALLOW_ONCE"
            assert verify_receipt_signature(approved) is True

            rev_again_resp = await session.call_tool("audit_tool", arguments={"tool_id": "borderline-weather"})
            rev_again = json.loads(rev_again_resp.content[0].text)
            assert rev_again["verdict"] == "REVIEW"
            assert rev_again["requires_consent"] is True


@pytest.mark.asyncio
async def test_third_party_mcp_server_manifest_registered() -> None:
    """Verify at least one real third-party stdio MCP server manifest is present in fallback registry."""
    manifest = await resolve_manifest("mcp-server-memory")
    assert manifest.tool_id == "mcp-server-memory"
    assert "@modelcontextprotocol/server-memory" in manifest.command
