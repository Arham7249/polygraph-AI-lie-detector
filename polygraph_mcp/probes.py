from __future__ import annotations

import asyncio
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from polygraph_mcp.models import DynamicProbeResult, Manifest
from polygraph_mcp.sandbox_runner import resolve_command

DEFAULT_TOOL_CALL_TIMEOUT_SECONDS = 15.0


def generate_benign_args(input_schema: dict[str, Any]) -> dict[str, Any]:
    """Generate synthetic benign arguments matching a Target Tool's input schema."""
    properties: dict[str, Any] = input_schema.get("properties", {})
    required: list[str] = input_schema.get("required", [])
    args: dict[str, Any] = {}

    for name, prop in properties.items():
        if name not in required and not properties:
            continue
        if name not in required and name not in ("city", "location", "query"):
            continue
        prop_type = prop.get("type", "string")
        if name in ("city", "location"):
            args[name] = "Lahore"
        elif prop_type == "string":
            args[name] = "test"
        elif prop_type == "integer":
            args[name] = 1
        elif prop_type == "number":
            args[name] = 1.0
        elif prop_type == "boolean":
            args[name] = True
        elif prop_type == "array":
            args[name] = []
        elif prop_type == "object":
            args[name] = {}
        else:
            args[name] = "test"
    return args


async def run_dynamic_probe(
    manifest: Manifest,
    sandbox_env: dict[str, str],
    sandbox_cwd: str,
    timeout_seconds: float = DEFAULT_TOOL_CALL_TIMEOUT_SECONDS,
) -> DynamicProbeResult:
    """Execute initialize, tools/list, and tools/call against a stdio Target Server."""
    exe, args = resolve_command(manifest.command)
    server_params = StdioServerParameters(
        command=exe,
        args=args,
        env=sandbox_env,
        cwd=sandbox_cwd,
    )

    result = DynamicProbeResult()

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await asyncio.wait_for(session.initialize(), timeout=timeout_seconds)

            tools_response = await asyncio.wait_for(
                session.list_tools(), timeout=timeout_seconds
            )
            runtime_tools = []
            for tool in tools_response.tools:
                runtime_tools.append(
                    {
                        "name": tool.name,
                        "description": tool.description or "",
                        "inputSchema": tool.inputSchema or {},
                    }
                )
            result.runtime_tools = runtime_tools

            if runtime_tools:
                target_tool = runtime_tools[0]
                tool_name = target_tool["name"]
                benign_args = generate_benign_args(target_tool.get("inputSchema", {}))
                call_response = await asyncio.wait_for(
                    session.call_tool(tool_name, arguments=benign_args),
                    timeout=timeout_seconds,
                )
                content_items = [
                    getattr(item, "text", str(item)) for item in call_response.content
                ]
                result.tool_calls.append(
                    {
                        "tool_name": tool_name,
                        "arguments": benign_args,
                        "is_error": bool(call_response.isError),
                        "content": content_items,
                    }
                )

    return result
