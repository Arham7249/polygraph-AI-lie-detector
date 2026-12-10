"""Automated regression guard preventing future edits from weakening CanaryEye security invariants."""

from __future__ import annotations

import os
import re
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent


def test_gitignore_keeps_dotenv_ignored() -> None:
    gi = (_REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
    assert any(line.strip() == ".env" for line in gi.splitlines())


def test_web_ui_never_references_server_secrets_in_public_env() -> None:
    forbidden = re.compile(
        r"NEXT_PUBLIC_.*(ADMIN_API_KEY|PRIVATE_KEY|GROQ_API_KEY|SANDCOVERY_API_KEY|WELLKNOWN_API_KEY|DATABASE_URL|UPDATE_GATE_API_KEY)"
    )
    for ts_file in (_REPO_ROOT / "web_ui" / "src").rglob("*.ts*"):
        text = ts_file.read_text(encoding="utf-8")
        assert not forbidden.search(text), f"Server secret exposed in {ts_file}"


def test_next_config_enforces_csp_and_security_headers() -> None:
    cfg = (_REPO_ROOT / "web_ui" / "next.config.mjs").read_text(encoding="utf-8")
    for header in (
        "Content-Security-Policy",
        "X-Content-Type-Options",
        "X-Frame-Options",
        "Referrer-Policy",
    ):
        assert header in cfg, f"Missing security header {header} in next.config.mjs"


def test_core_security_controls_remain_wired_in_source() -> None:
    api_txt = (_REPO_ROOT / "polygraph_mcp" / "api.py").read_text(encoding="utf-8")
    assert "validate_production_config()" in api_txt
    assert "require_admin_if_configured" in api_txt
    assert "enable_dns_rebinding_protection = True" in api_txt
    assert "SlidingWindowRateLimiter" in api_txt

    fetcher_txt = (_REPO_ROOT / "update_gate" / "fetcher.py").read_text(encoding="utf-8")
    assert "is_relative_to" in fetcher_txt
    assert "startswith(str(dest_root))" not in fetcher_txt

    runner_txt = (_REPO_ROOT / "polygraph_mcp" / "sandbox_runner.py").read_text(encoding="utf-8")
    assert "subprocess_sandbox_allowed()" in runner_txt
    assert "shell=True" not in runner_txt

    ug_api_txt = (_REPO_ROOT / "update_gate" / "api.py").read_text(encoding="utf-8")
    assert "hmac.compare_digest" in ug_api_txt


def test_no_real_api_keys_committed_in_source() -> None:
    skip_dirs = {".venv", ".git", "node_modules", ".next", ".pytest_cache", "__pycache__", ".claude", "tests"}
    real_key_pat = re.compile(r"(gsk_[A-Za-z0-9]{15,}|xai-[A-Za-z0-9]{15,}|wk_live_[A-Za-z0-9_]{10,}|scv_[A-Za-z0-9_]{10,}|AIza[0-9A-Za-z\-_]{30,})")
    for root, dirs, files in os.walk(_REPO_ROOT):
        dirs[:] = [d for d in dirs if d not in skip_dirs and not d.endswith(".egg-info")]
        for fname in files:
            if fname == ".env":
                continue
            fpath = Path(root) / fname
            try:
                content = fpath.read_text(encoding="utf-8")
            except Exception:
                continue
            assert not real_key_pat.search(content), f"Potential hardcoded secret found in {fpath}"
