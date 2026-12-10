# 02: Enable Postgres Receipt Persistence for Serverless Scaling

**What to build:** Add `psycopg[binary]` to `pyproject.toml` (and `requirements.txt` if used by Vercel), provision a managed Postgres database (`DATABASE_URL` with `sslmode=require`), and verify `polygraph_mcp/receipt_store.py` persists and queries Ed25519 Receipts across cold starts.

**Blocked by:** 01-vercel-monorepo-and-same-origin-routing

**Status:** todo

- [ ] Add `psycopg[binary]>=3.2.0` to `pyproject.toml` dependencies.
- [ ] Verify `ReceiptStore` schema auto-creation (`polygraph_receipts`), `save()`, `get()`, and `list_all()` against a real Postgres instance with `sslmode=require`.
- [ ] Verify Ed25519 signatures remain valid across separate Vercel invocations using a fixed `CANARYEYE_ED25519_PRIVATE_KEY` (`GET /api/public-key` + `POST /api/receipt/verify`).
- [ ] Add `pytest` coverage (mocked/fake psycopg connection or integration test) verifying `DATABASE_URL` save/get/list SQL path executes cleanly.

### Security Guardrails

- [ ] Use parameterized SQL queries exclusively in `polygraph_mcp/receipt_store.py` (zero string interpolation).
- [ ] Enforce `sslmode=require` on non-local `DATABASE_URL` in `CANARYEYE_ENV=production`.
- [ ] Never overwrite or mutate signed Ed25519 Receipts without valid signature verification and countersigning (`approve_once` / `deny_and_block`).
