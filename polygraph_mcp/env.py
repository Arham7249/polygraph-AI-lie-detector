from __future__ import annotations

import os
import sys
from pathlib import Path

_DEFAULT_DOTENV_PATH = Path(__file__).resolve().parent.parent / ".env"


def get_env_alias(primary: str, fallback: str, default: str = "") -> str:
    """Return primary env var if non-empty, else fallback env var, else default."""
    val = os.environ.get(primary, "").strip()
    if val:
        return val
    fb = os.environ.get(fallback, "").strip()
    if fb:
        return fb
    return default


def load_dotenv_if_present(dotenv_path: Path | None = None) -> None:
    """Load non-empty KEY=VALUE pairs from .env into os.environ without overwriting existing keys."""
    if dotenv_path is None and (os.environ.get("PYTEST_CURRENT_TEST") or "pytest" in sys.modules):
        return
    path = dotenv_path or _DEFAULT_DOTENV_PATH
    if not path.is_file():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key and value:
            os.environ.setdefault(key, value)
