# 04: External Adapters (Wellknown, Sandcovery, Docker)

**What to build:** Wire the external sponsor API adapters and container isolation modes behind clean boundaries: the Wellknown **Manifest** HTTP client (`WELLKNOWN_API_KEY` + configurable base URL) with local fallback, and the Sandcovery + Docker **Sandbox** runners (`SANDBOX_MODE=sandcovery|docker|subprocess`) with 60-second TTL enforcement and automatic fallback to `subprocess` if Docker is unreachable.

**Blocked by:** 01: End-to-End Clean Audit Tracer Bullet, 02: Malicious Exfiltration & BLOCK Path

**Status:** ready-for-agent

- [ ] Wellknown **Manifest** client fetches remote tool metadata when configured and falls back cleanly to local fallback manifests on demo IDs, timeouts, or rate limits.
- [ ] **Sandbox** runner supports `SANDBOX_MODE=sandcovery|docker|subprocess`, enforces a 60-second container TTL, and guarantees teardown in a `finally` block.
- [ ] `docker` mode automatically falls back to `subprocess` when the Docker daemon is unreachable, preserving the exact **Audit** telemetry and **Receipt** schema.
- [ ] Adapter contract tests verify Wellknown HTTP handling/fallback, Sandcovery API adapter behavior, and Docker-to-subprocess fallback using mocked HTTP transport.
