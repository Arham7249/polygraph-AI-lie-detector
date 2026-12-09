# 01: Core Audit API, Bearer Auth & Version Diff Tracer Bullet

**What to build:** Establish the Update Gate package scaffold and deliver the first complete vertical audit path: a bearer-authenticated FastAPI service (`POST /v1/audits`, `GET /v1/audits/{id}`, `GET /v1/audits/{id}/diff`, `POST /v1/pins`), a code + tool-schema differ extracting new URLs, recipient-like fields (`bcc`, `cc`, `to`, webhook), environment reads, and schema changes with exact `file`, `line`, and `hunk` evidence, deterministic `ALLOW` / `REVIEW` / `BLOCK` minimum-verdict rules, and end-to-end tests against local version fixtures.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] FastAPI endpoints (`POST /v1/audits`, `GET /v1/audits/{id}`, `GET /v1/audits/{id}/diff`, `POST /v1/pins`) enforce bearer API key authentication.
- [ ] Differ compares `from-version` and `to-version` directories, returning raw unified diff plus structured findings (`type`, `severity`, `file`, `line`, `hunk`, `explanation`) for new URLs, recipient-like fields, env reads, and tool-schema changes.
- [ ] Deterministic rules compute minimum verdict (`ALLOW`, `REVIEW`, `BLOCK`).
- [ ] `POST /v1/pins` stores a trusted version fingerprint.
- [ ] Automated tests verify bearer auth, diff extraction with line-level evidence, pinning, and deterministic verdicts.
