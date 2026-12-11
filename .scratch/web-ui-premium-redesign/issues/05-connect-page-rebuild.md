# 05: Connect Page Rebuild

**What to build:** Rebuild the agent configuration experience as `/connect`, preserving every generated snippet, path, and copy affordance.

**Blocked by:** 01, 02, 03 only. No Figma screen is produced for `/connect` — design it in code; forms, client tabs, and code blocks are faster to validate against real content (long MCP URLs, 64-char hex, TOML).

**Status:** todo

- [ ] Client picker for Antigravity, Claude Code, Cursor, OpenAI Codex, Claude Desktop with the exact config paths from the current implementation.
- [ ] Remote/local transport toggle; editable MCP URL defaulting to `${apiBaseUrl}/mcp` and re-syncing with the API base until the user edits it (preserve `urlEdited` semantics).
- [ ] Render JSON for JSON clients and TOML for Codex, including the remote `mcp-remote` entry for Claude Desktop and `uvx canaryeye-mcp` for local.
- [ ] CLI one-liners for Claude Code and Codex; local-checkout hint (`uvx --from . canaryeye-mcp`, `python -m polygraph_mcp.server`).
- [ ] “Try it” prompt card, agent guardrail rule card, and copy buttons with copied state.
- [ ] Verified Target Bundle: locked unless `PASS` or `REVIEW` + `ALLOW_ONCE`; explicit BLOCK message; correct target command from the custom form when present, otherwise `python -m demo_suite.<tool_id_with_underscores>`.
- [ ] Copy failures (clipboard denied) fall back gracefully without breaking the page.

### Security Guardrails

- [ ] Generated snippets contain no operator key, private key, or admin secret. Do not offer a “copy key” action.
- [ ] Only the public MCP endpoint URL and public snippets are copied.
- [ ] Keep `next.config.mjs` CSP unchanged.

### Verification

- [ ] `npm run build` passes.
- [ ] Manual matrix: 5 clients × 2 transports produce the expected JSON/TOML/CLI, verified against the previous implementation.
- [ ] Bundle lock/unlock verified for PASS, ALLOW_ONCE, REVIEW-pending, and BLOCK.
- [ ] `.venv/Scripts/python.exe -m pytest -q` → 72 passed.
