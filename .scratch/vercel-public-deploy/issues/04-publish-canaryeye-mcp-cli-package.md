# 04: Package & Publish canaryeye-mcp for Zero-Clone Local Stdio Users

**What to build:** Build and publish the `canaryeye-mcp` Python distribution (Wheel + sdist) so anyone selecting **Local Stdio (`uvx`)** in the Web UI can run `uvx canaryeye-mcp` immediately without cloning the repo, and verify `uvx --from git+https://github.com/Arham7249/Canary-eye canaryeye-mcp` as an immediate fallback.

**Blocked by:** None (can start immediately)

**Status:** todo

- [ ] Verify `python -m build` produces clean wheel and sdist including `polygraph_mcp/manifests_fallback.json` and `update_gate/node_hook.js`.
- [ ] Test installing the built wheel in a clean isolated virtualenv outside the repo (`tmp_path`) and running `canaryeye-mcp --help` and `audit_tool("safe-weather")` over stdio.
- [ ] Publish `canaryeye-mcp` to PyPI (or TestPyPI first) and update [README.md](README.md) if any package details change.

### Security Guardrails

- [ ] Verify `.env` and any local test files are excluded from the built wheel/sdist (`python -m build` inspection before upload).
- [ ] Never embed API keys or private keys in package data (`manifests_fallback.json` or scripts).
