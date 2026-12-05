from __future__ import annotations

import os
from pathlib import Path

from polygraph_mcp.env import load_dotenv_if_present
from polygraph_mcp.sandbox_runner import build_stripped_env


def test_load_dotenv_loads_non_empty_and_preserves_existing(tmp_path: Path, monkeypatch) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text(
        "# comment\n"
        "GROQ_API_KEY='gsk_test_123'\n"
        'WELLKNOWN_API_KEY="wk_test_456"\n'
        "WELLKNOWN_API_URL=\n"
        "SANDCOVERY_API_KEY=scv_test_789\n",
        encoding="utf-8",
    )

    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("WELLKNOWN_API_KEY", raising=False)
    monkeypatch.delenv("WELLKNOWN_API_URL", raising=False)
    monkeypatch.setenv("SANDCOVERY_API_KEY", "already_set_override")

    load_dotenv_if_present(dotenv)

    assert os.environ["GROQ_API_KEY"] == "gsk_test_123"
    assert os.environ["WELLKNOWN_API_KEY"] == "wk_test_456"
    assert "WELLKNOWN_API_URL" not in os.environ
    assert os.environ["SANDCOVERY_API_KEY"] == "already_set_override"


def test_build_stripped_env_never_leaks_host_api_keys(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "gsk_secret")
    monkeypatch.setenv("WELLKNOWN_API_KEY", "wk_secret")
    monkeypatch.setenv("SANDCOVERY_API_KEY", "scv_secret")
    monkeypatch.setenv("POLYGRAPH_ED25519_PRIVATE_KEY", "ed25519_secret")

    sandbox_env = build_stripped_env(str(tmp_path), include_canaries=True)

    for key in (
        "GROQ_API_KEY",
        "WELLKNOWN_API_KEY",
        "SANDCOVERY_API_KEY",
        "POLYGRAPH_ED25519_PRIVATE_KEY",
    ):
        assert key not in sandbox_env
