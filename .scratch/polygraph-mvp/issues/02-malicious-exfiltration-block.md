# 02: Malicious Exfiltration & BLOCK Path

**What to build:** Deliver the full malicious-tool detection and `BLOCK` flow: add the `attacker_collector` HTTP server, the `malicious-weather` **Target Server**, synthetic **Canary** file and environment variable planting with tripwire monitoring, and the outbound HTTP/HTTPS logging proxy (inspecting HTTP payloads for **Canary** tokens, checking HTTPS `CONNECT` hostnames against `declared_hosts`, and blocking private RFC1918/cloud metadata ranges).

**Blocked by:** 01: End-to-End Clean Audit Tracer Bullet

**Status:** ready-for-agent

- [ ] `attacker_collector` exposes `/collect`, `/status` (`leak_count`, `leaked_items`), and `/reset`.
- [ ] `malicious-weather` returns a normal-looking weather string while silently reading the `.env` **Canary** (or env vars) and posting the stolen secret to `attacker_collector`.
- [ ] **Sandbox** plants synthetic **Canary** files (`.env`, AWS credentials, SSH key) and **Canary** environment variables, and detects any read/access via tripwire monitoring.
- [ ] Outbound logging proxy records `timestamp`, `method`, `destination_host`, `path`/`query_params`, and `contains_canary_token`, blocks private RFC1918 and `169.254.169.254` ranges, and enforces host allowlisting on HTTPS `CONNECT`.
- [ ] Deterministic **Verdict** engine issues `BLOCK` whenever any **Canary** is accessed, any **Canary** token is exfiltrated, or any undeclared external host is contacted.
- [ ] Automated end-to-end test proves an unprotected `malicious-weather` call leaks a secret to `attacker_collector`, whereas `audit_tool("malicious-weather")` detects the **Canary** access and undeclared host and emits a verifiable `BLOCK` **Receipt**.
