from __future__ import annotations

import asyncio
import ipaddress
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlsplit


def _utc_now_iso() -> str:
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


class OutboundLoggingProxy:
    """Lightweight asyncio HTTP/HTTPS forward proxy for Sandbox outbound telemetry."""

    def __init__(
        self,
        declared_hosts: list[str] | None = None,
        canary_tokens: tuple[str, ...] | list[str] = (),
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
                    "timestamp": _utc_now_iso(),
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
            "timestamp": _utc_now_iso(),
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
        if not any(
            hdr_line.lower().startswith("connection:")
            for hdr_line in rebuilt_lines[1:]
        ):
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
    async def _pipe(src: asyncio.StreamReader, dst: asyncio.StreamWriter) -> None:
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
