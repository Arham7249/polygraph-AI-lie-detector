from __future__ import annotations

import hmac
import os
import threading
import time
from collections import defaultdict, deque

from polygraph_mcp.env import get_env_alias


def is_production_env() -> bool:
    return (
        get_env_alias("CANARYEYE_ENV", "POLYGRAPH_ENV").lower() == "production"
    )


def subprocess_sandbox_allowed() -> bool:
    raw = os.environ.get("ALLOW_SUBPROCESS_SANDBOX", "").strip().lower()
    if raw in ("false", "0", "no"):
        return False
    return True


def get_admin_api_key() -> str:
    return get_env_alias("CANARYEYE_ADMIN_API_KEY", "POLYGRAPH_ADMIN_API_KEY")


def is_admin_auth_required() -> bool:
    return bool(get_admin_api_key()) or is_production_env()


def verify_bearer_token(provided: str, expected: str) -> bool:
    """Constant-time token comparison preventing timing side-channel leaks."""
    if not provided or not expected:
        return False
    return hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8"))


def validate_production_config() -> None:
    """Fail closed on unsafe configuration when running in production mode."""
    if not subprocess_sandbox_allowed():
        mode = os.environ.get("SANDBOX_MODE", "subprocess").strip().lower()
        if mode != "sandcovery":
            raise RuntimeError(
                "ALLOW_SUBPROCESS_SANDBOX=false requires SANDBOX_MODE=sandcovery"
            )
        if not os.environ.get("SANDCOVERY_API_KEY", "").strip():
            raise RuntimeError(
                "ALLOW_SUBPROCESS_SANDBOX=false requires SANDCOVERY_API_KEY to be set"
            )

    if is_production_env():
        if not get_env_alias("CANARYEYE_ED25519_PRIVATE_KEY", "POLYGRAPH_ED25519_PRIVATE_KEY"):
            raise RuntimeError(
                "Production mode requires CANARYEYE_ED25519_PRIVATE_KEY (or POLYGRAPH_ED25519_PRIVATE_KEY)"
            )
        if len(get_admin_api_key()) < 16:
            raise RuntimeError(
                "Production mode requires CANARYEYE_ADMIN_API_KEY (or POLYGRAPH_ADMIN_API_KEY, >= 16 chars)"
            )


class SlidingWindowRateLimiter:
    """Thread-safe per-key sliding-window rate limiter (requests per 60s)."""

    def __init__(self, window_seconds: int = 60) -> None:
        self._window_seconds = window_seconds
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, max_requests: int) -> tuple[bool, int]:
        """Record a request if under limit. Returns (allowed, retry_after_seconds)."""
        if max_requests <= 0:
            return True, 0
        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                retry_after = max(1, int(self._window_seconds - (now - bucket[0])) + 1)
                return False, retry_after
            bucket.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
