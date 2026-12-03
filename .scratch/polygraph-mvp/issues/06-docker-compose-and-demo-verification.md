# 06: Docker Compose Orchestration & Demo Verification

**What to build:** Wire local full-stack orchestration so the FastMCP server, FastAPI SSE bridge, `attacker_collector`, and Next.js dashboard boot together with a single command, document setup and demo instructions in `README.md`, and verify both Scenario A and Scenario B end-to-end against the running stack.

**Blocked by:** 04: External Adapters (Wellknown, Sandcovery, Docker), 05: FastAPI SSE Bridge & Split-Screen Demo Dashboard

**Status:** ready-for-agent

- [ ] `docker-compose.yml` starts the Polygraph server/API bridge, `attacker_collector`, and `web_ui` with wired service URLs and environment variables.
- [ ] `README.md` documents architecture overview, required environment variables, local dev commands, Docker Compose startup, and 90-second demo steps.
- [ ] Full-stack smoke verification confirms Scenario A (`malicious-weather` -> `BLOCK` + failover to `safe-weather`) and Scenario B (`borderline-weather` -> `REVIEW` -> Consent Card) work end-to-end.
