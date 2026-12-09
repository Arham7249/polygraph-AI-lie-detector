# 06: CLI, Grok Demo Agent & Adjacent-Version Evaluation

**What to build:** Deliver the Update Gate CLI (`update-gate audit ...`, `update-gate pin ...`, `update-gate replay-postmark`), the Grok function-calling demo agent (asks Wellknown for a server, then invokes Update Gate on the candidate), the adjacent-version evaluation runner reporting honest false-positive rate, and `README.md` documentation.

**Blocked by:** 02: npm & PyPI Package Fetcher + Provenance Regression Flag, 03: Node Preload Hook, Differential Sandbox & Postmark Replay, 04: xAI Grok Judge & Explainer (No-Downgrade Enforcement), 05: Wellknown Streamable-HTTP Client, MCP Registry Fallback & Remote Snapshots

**Status:** ready-for-agent

- [ ] CLI supports running audits, viewing diffs, pinning versions, and running the labeled Postmark replay.
- [ ] Grok function-calling demo agent discovers a server via Wellknown and runs Update Gate on the candidate.
- [ ] Evaluation runner audits adjacent versions of servers and outputs a structured summary including false-positive count/rate.
- [ ] `README.md` documents Update Gate API, CLI, environment variables (`WELLKNOWN_API_KEY`, `SANDCOVERY_API_KEY`, `XAI_API_KEY`), and the clearly labeled Postmark reconstruction.
