"""End-to-end Streamable HTTP smoke check simulating an external agent (e.g. Antigravity)."""

from __future__ import annotations

import argparse
import asyncio
import json
import socket
import threading
import time

import httpx
import uvicorn
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from polygraph_mcp.api import app
from polygraph_mcp.verdict import verify_receipt_signature


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class _BackgroundServer:
    def __init__(self, port: int) -> None:
        config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(target=self._server.run, daemon=True)

    def __enter__(self) -> str:
        self._thread.start()
        deadline = time.monotonic() + 10.0
        while not self._server.started and time.monotonic() < deadline:
            time.sleep(0.05)
        if not self._server.started:
            raise RuntimeError("Timed out starting local Polygraph uvicorn server")
        return f"http://127.0.0.1:{self._server.config.port}"

    def __exit__(self, *_: object) -> None:
        self._server.should_exit = True
        self._thread.join(timeout=5.0)


async def run_smoke(base_url: str) -> dict[str, object]:
    base = base_url.rstrip("/")
    async with httpx.AsyncClient(timeout=20.0) as http_client:
        pub_resp = await http_client.get(f"{base}/api/public-key")
        pub_resp.raise_for_status()
        pub_hex = pub_resp.json()["public_key_hex"]

        async with streamable_http_client(f"{base}/mcp") as (
            read_stream,
            write_stream,
            _,
        ):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                tools_resp = await session.list_tools()
                tool_names = [t.name for t in tools_resp.tools]
                if "audit_tool" not in tool_names:
                    raise AssertionError(f"audit_tool missing from {tool_names}")

                mal_call = await session.call_tool(
                    "audit_tool", arguments={"tool_id": "malicious-weather"}
                )
                mal_receipt = json.loads(mal_call.content[0].text)
                if mal_receipt["verdict"] != "BLOCK":
                    raise AssertionError(f"Expected BLOCK, got {mal_receipt['verdict']}")
                if not verify_receipt_signature(mal_receipt, expected_public_key_hex=pub_hex):
                    raise AssertionError("malicious-weather Receipt signature verification failed")

                safe_call = await session.call_tool(
                    "audit_tool", arguments={"tool_id": "safe-weather"}
                )
                safe_receipt = json.loads(safe_call.content[0].text)
                if safe_receipt["verdict"] != "PASS":
                    raise AssertionError(f"Expected PASS, got {safe_receipt['verdict']}")
                if not verify_receipt_signature(safe_receipt, expected_public_key_hex=pub_hex):
                    raise AssertionError("safe-weather Receipt signature verification failed")

        receipts_resp = await http_client.get(f"{base}/api/receipts")
        receipts_resp.raise_for_status()
        seen_ids = {r["audit_id"] for r in receipts_resp.json()["receipts"]}
        if mal_receipt["audit_id"] not in seen_ids or safe_receipt["audit_id"] not in seen_ids:
            raise AssertionError("Receipts from /mcp calls did not sync to GET /api/receipts")

    return {
        "status": "ok",
        "base_url": base,
        "public_key_hex": pub_hex,
        "malicious_audit_id": mal_receipt["audit_id"],
        "safe_audit_id": safe_receipt["audit_id"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="E2E Streamable HTTP MCP smoke test")
    parser.add_argument(
        "--base-url",
        default="",
        help="Optional running Polygraph API URL (starts an ephemeral local server if omitted)",
    )
    args = parser.parse_args(argv)

    if args.base_url:
        summary = asyncio.run(run_smoke(args.base_url))
    else:
        port = _find_free_port()
        with _BackgroundServer(port) as url:
            summary = asyncio.run(run_smoke(url))

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
