# 02: Persistent Postgres Storage for Receipts & Collector State

**What to build:** Replace the in-memory `_RECEIPT_STORE` (`polygraph_mcp/api.py`) and in-memory `_state` (`demo_suite/attacker_collector.py`) with persistent Postgres storage (Neon Postgres via `DATABASE_URL`), so audit **Receipts**, consent decisions, and demo telemetry survive serverless cold starts and horizontal scaling.

**Blocked by:** 01: Vercel Monorepo & Python Function Wiring

**Status:** todo

- [ ] Add a clean DB persistence layer (`polygraph_mcp/storage.py`) supporting Postgres when `DATABASE_URL` is configured and falling back to in-memory storage for offline `pytest` runs.
- [ ] Persist **Receipts** (`audit_id`, `user_id`, `tool_id`, `verdict`, `receipt_json`, `created_at`) and `ALLOW_ONCE` / `DENY` consent updates across requests.
- [ ] Require a configured persistent `POLYGRAPH_ED25519_PRIVATE_KEY` in production mode so signatures remain verifiable across serverless invocations.
- [ ] Add `pytest` coverage verifying receipt persistence, lookup, and signature verification across simulated restarts.

### Security Guardrails

- [ ] Use parameterized queries exclusively (zero string-interpolated SQL) to prevent SQL injection from untrusted `tool_id` or `audit_id` inputs, and require TLS (`sslmode=require`) on `DATABASE_URL` in production.
- [ ] Fail startup when `POLYGRAPH_ENV=production` and `POLYGRAPH_ED25519_PRIVATE_KEY` is unset—never auto-generate an ephemeral dev keypair in production.
- [ ] Store and verify the full canonical Ed25519 **Receipt** JSON; never allow updates to mutate a signed receipt without countersigning (`approve_once` / `deny_and_block`).
