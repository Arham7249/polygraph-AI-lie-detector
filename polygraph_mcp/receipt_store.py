from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from polygraph_mcp.env import get_env_alias
from polygraph_mcp.security import is_production_env

MAX_RECEIPTS = 200


def _validate_audit_id(audit_id: str) -> str:
    cleaned = str(audit_id).strip()
    if not cleaned or len(cleaned) > 80:
        raise ValueError("audit_id must be between 1 and 80 characters")
    return cleaned


def _resolve_file_path() -> Path | None:
    configured = get_env_alias("CANARYEYE_RECEIPT_STORE_PATH", "POLYGRAPH_RECEIPT_STORE_PATH")
    if configured:
        return Path(configured)
    # Keep pytest runs isolated in memory unless a test explicitly sets POLYGRAPH_RECEIPT_STORE_PATH.
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return None
    return Path(tempfile.gettempdir()) / "canaryeye_receipts.json"


def _validate_database_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("postgres", "postgresql"):
        raise ValueError("DATABASE_URL must use postgres:// or postgresql:// scheme")
    if is_production_env():
        is_local = (parsed.hostname or "") in ("localhost", "127.0.0.1", "::1")
        if not is_local and "sslmode=require" not in url:
            raise ValueError("Production DATABASE_URL must enforce sslmode=require")
    return url


class ReceiptStore:
    """Thread-safe receipt persistence supporting memory, atomic JSON file, and Postgres."""

    def __init__(
        self,
        file_path: Path | None = None,
        database_url: str | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._memory: dict[str, dict[str, Any]] = {}
        self._file_path = file_path
        self._database_url = (
            _validate_database_url(database_url) if database_url else None
        )
        self._pg_initialized = False

    def _load_file_locked(self) -> dict[str, dict[str, Any]]:
        if self._file_path is None or not self._file_path.exists():
            return {}
        try:
            raw = json.loads(self._file_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
        if not isinstance(raw, list):
            return {}
        loaded: dict[str, dict[str, Any]] = {}
        for item in raw:
            if isinstance(item, dict) and isinstance(item.get("audit_id"), str):
                loaded[item["audit_id"]] = item
        return loaded

    def _save_file_locked(self, items: list[dict[str, Any]]) -> None:
        if self._file_path is None:
            return
        self._file_path.parent.mkdir(parents=True, exist_ok=True)
        bounded = items[-MAX_RECEIPTS:]
        payload = json.dumps(bounded, ensure_ascii=False, indent=2)
        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=str(self._file_path.parent),
                prefix=".polygraph_receipts_",
                suffix=".tmp",
                delete=False,
            ) as tmp:
                tmp.write(payload)
                tmp_path = Path(tmp.name)
            os.replace(tmp_path, self._file_path)
        except Exception:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)
            raise

    def _ensure_pg_schema(self, conn: Any) -> None:
        if self._pg_initialized:
            return
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS polygraph_receipts (
                audit_id TEXT PRIMARY KEY,
                tool_id TEXT NOT NULL,
                verdict TEXT NOT NULL,
                receipt_json JSONB NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
        self._pg_initialized = True

    def save(self, receipt: dict[str, Any]) -> dict[str, Any]:
        audit_id = _validate_audit_id(receipt.get("audit_id", ""))
        tool_id = str(receipt.get("tool", {}).get("tool_id", "unknown"))
        verdict = str(receipt.get("verdict", "UNKNOWN"))

        if self._database_url:
            try:
                import psycopg  # type: ignore[import-not-found]
            except ImportError as exc:
                if is_production_env():
                    raise RuntimeError(
                        "DATABASE_URL is configured in production but psycopg is not installed"
                    ) from exc
            else:
                with psycopg.connect(self._database_url) as conn:
                    self._ensure_pg_schema(conn)
                    conn.execute(
                        """
                        INSERT INTO polygraph_receipts (audit_id, tool_id, verdict, receipt_json)
                        VALUES (%s, %s, %s, %s::jsonb)
                        ON CONFLICT (audit_id) DO UPDATE SET
                            verdict = EXCLUDED.verdict,
                            receipt_json = EXCLUDED.receipt_json,
                            updated_at = NOW()
                        """,
                        (audit_id, tool_id, verdict, json.dumps(receipt)),
                    )
                    conn.commit()
                return receipt

        with self._lock:
            if self._file_path is not None:
                merged = self._load_file_locked()
                merged[audit_id] = receipt
                ordered = list(merged.values())[-MAX_RECEIPTS:]
                self._memory = {r["audit_id"]: r for r in ordered}
                self._save_file_locked(ordered)
            else:
                # Re-insert to keep recency order bounded by MAX_RECEIPTS.
                self._memory.pop(audit_id, None)
                self._memory[audit_id] = receipt
                while len(self._memory) > MAX_RECEIPTS:
                    oldest_key = next(iter(self._memory))
                    self._memory.pop(oldest_key, None)
        return receipt

    def get(self, audit_id: str) -> dict[str, Any] | None:
        cleaned = _validate_audit_id(audit_id)

        if self._database_url:
            try:
                import psycopg  # type: ignore[import-not-found]
            except ImportError:
                pass
            else:
                with psycopg.connect(self._database_url) as conn:
                    self._ensure_pg_schema(conn)
                    row = conn.execute(
                        "SELECT receipt_json FROM polygraph_receipts WHERE audit_id = %s",
                        (cleaned,),
                    ).fetchone()
                    if row is None:
                        return None
                    data = row[0]
                    return data if isinstance(data, dict) else json.loads(data)

        with self._lock:
            if self._file_path is not None:
                self._memory = self._load_file_locked()
            return self._memory.get(cleaned)

    def list_all(self, limit: int = 100) -> list[dict[str, Any]]:
        capped = max(1, min(limit, MAX_RECEIPTS))

        if self._database_url:
            try:
                import psycopg  # type: ignore[import-not-found]
            except ImportError:
                pass
            else:
                with psycopg.connect(self._database_url) as conn:
                    self._ensure_pg_schema(conn)
                    rows = conn.execute(
                        "SELECT receipt_json FROM polygraph_receipts ORDER BY updated_at DESC LIMIT %s",
                        (capped,),
                    ).fetchall()
                    out: list[dict[str, Any]] = []
                    for (data,) in rows:
                        out.append(data if isinstance(data, dict) else json.loads(data))
                    return out

        with self._lock:
            if self._file_path is not None:
                self._memory = self._load_file_locked()
            return list(reversed(list(self._memory.values())))[:capped]

    def clear(self) -> None:
        with self._lock:
            self._memory.clear()
            if self._file_path is not None and self._file_path.exists():
                self._file_path.unlink(missing_ok=True)


_STORES: dict[tuple[str, str], ReceiptStore] = {}
_STORE_LOCK = threading.Lock()


def get_receipt_store() -> ReceiptStore:
    """Return the ReceiptStore matching current environment configuration."""
    db_url = os.environ.get("DATABASE_URL", "").strip()
    file_path = None if db_url else _resolve_file_path()
    key = (db_url, str(file_path) if file_path is not None else "")
    with _STORE_LOCK:
        store = _STORES.get(key)
        if store is None:
            store = ReceiptStore(file_path=file_path, database_url=db_url or None)
            _STORES[key] = store
        return store
