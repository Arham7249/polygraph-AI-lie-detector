# CanaryEye Agent Instructions

## Checks

Run these before claiming a change is done, and report the command and its result.

- Python: `.venv/Scripts/python.exe -m pytest -q` on Windows, `.venv/bin/python -m pytest -q` elsewhere (68+ tests). The suite runs offline; `GROQ_API_KEY` is optional and the deterministic static-probe fallback is the path without it.
- Web UI: `cd web_ui && npm run build` (TypeScript check plus production build).
- CI runs both on every push and pull request. When local and CI disagree, CI is authoritative.

## Ticket Workflow (Required)

1. Read `.scratch/<feature-slug>/spec.md` and check `Blocked by:` on the target ticket in `.scratch/<feature-slug>/issues/` before editing code.
2. Follow the ticket's `### Security Guardrails` checklist and verify `tests/test_security_invariants_guard.py` passes before marking a ticket `done`.
3. Update `Status:` (`todo` -> `claimed` -> `done`) and record exact verified check results under `## Comments`.

## Non-Negotiable Security Invariants

Any agent modifying this repository MUST preserve these controls (enforced by `tests/test_production_hardening.py` and `tests/test_security_invariants_guard.py`):

- **Fail-closed production startup:** `validate_production_config()` must require `CANARYEYE_ED25519_PRIVATE_KEY`, `CANARYEYE_ADMIN_API_KEY` (>= 16 chars), and `SANDBOX_MODE=sandcovery` + `SANDCOVERY_API_KEY` when `ALLOW_SUBPROCESS_SANDBOX=false`.
- **No host subprocess fallback in production:** Never fall back to `create_subprocess_sandbox` when `ALLOW_SUBPROCESS_SANDBOX=false`, and never allow custom commands in `CANARYEYE_ENV=production` without `SANDBOX_MODE=sandcovery`.
- **Constant-time admin auth:** Keep `require_admin_if_configured` (`hmac.compare_digest` via `verify_bearer_token`) on `/api/audit/custom/stream`, `/api/consent/approve`, and `/api/consent/deny`, and constant-time bearer auth on `update_gate/api.py` (refusing `dev-update-gate-key` in production).
- **No leaked secrets in client bundles or git:** Never reference `ADMIN_API_KEY`, `PRIVATE_KEY`, `GROQ_API_KEY`, `SANDCOVERY_API_KEY`, `WELLKNOWN_API_KEY`, `DATABASE_URL`, or `UPDATE_GATE_API_KEY` in `NEXT_PUBLIC_*`, and keep `.env` in `.gitignore`.
- **SSRF, DNS-rebinding & archive safety:** Preserve `validate_declared_hosts()`, `is_blocked_host_or_dns()`, undeclared-host blocking before DNS lookup, `MAX_PROXY_BODY_BYTES`, FastMCP `enable_dns_rebinding_protection=True`, `target.is_relative_to(dest_root)` in `update_gate/fetcher.py`, parameterized SQL + `sslmode=require` in `polygraph_mcp/receipt_store.py`, `shell=False` in `execute_remote_probe`, and CSP/security headers in `web_ui/next.config.mjs`.

## Agent skills

Workflow skills (Matt Pocock's set) live at `.claude/skills/`, one directory per skill with a `SKILL.md`. Read `.claude/skills/<name>/SKILL.md` directly when your harness does not offer the skill, and resolve its bundled `agents/`, `scripts/` and reference files relative to its own directory.

Highest-traffic: **`grill-me`** (stress-test a plan before coding), **`tdd`** (test-first red-green-refactor against `tests/`), **`code-review`** (parallel review of working-tree changes), **`retro`** (end-of-session retrospective). **`ask-matt`** routes when unsure which workflow fits.

### Issue tracker

Issues and specs are tracked as local markdown files under `.scratch/<feature-slug>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default canonical triage labels (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout (`GLOSSARY.md` and `docs/adr/` at the repo root). See `docs/agents/domain.md`.
