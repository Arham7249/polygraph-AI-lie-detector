# 02: Typed API Client, SSE Parsing & Hooks

**What to build:** Extract the data layer currently embedded in `page.tsx`, `AuditConnectPanel.tsx`, `ReceiptLab.tsx`, and `ReceiptInspector.tsx` into typed, testable modules. Behavior, endpoints, and payloads must not change.

**Blocked by:** None

**Status:** todo

- [ ] `src/lib/api.ts`: resolve base URL as `NEXT_PUBLIC_CANARYEYE_API_URL || NEXT_PUBLIC_POLYGRAPH_API_URL || "http://127.0.0.1:8000"`; expose typed calls for `health`, `publicKey`, `tools`, `receipts`, `verifyReceipt`, `consent(action, auditId, operatorKey?)`.
- [ ] `src/lib/sse.ts`: shared SSE event parser for both stream transports. Preset uses `EventSource`; custom uses `fetch` + `ReadableStream` with `\n\n` framing. Preserve event names `step`, `verdict`, `failover`, `complete` and the `BLOCK`-stays-open behavior.
- [ ] `src/lib/agentConfig.ts`: move the pure formatters out of `AgentConfigGenerator` — `buildCanaryEyeEntry`, `buildCliCommand`, `buildCanaryEyeConfigSnippet`, `buildVerifiedBundleSnippet`, client metadata, prompt/rule snippets. Add unit tests for all five clients × remote/local and for Codex TOML.
- [ ] Hooks: `useHealth` (15 s poll, manual retry), `useTools` (fallback presets on failure), `useAuditStream` (steps, receipt, consent requirement, error, abort/cleanup), `useReceipts` (fetch + 3 s live sync + merge/dedupe by `audit_id` preferring `consent_decision`).
- [ ] Type `AuditReceipt` in `src/lib/types.ts` and re-export for components; keep field names identical to the backend receipt.
- [ ] Abort in-flight streams and polls on unmount/route change; surface a single user-facing error string per failure.

### Security Guardrails

- [ ] Operator key lives only in hook state; never persisted to storage, URL, or logs, and only sent as `Authorization: Bearer` to the configured API base.
- [ ] No `NEXT_PUBLIC_*` reference to any server secret name.
- [ ] Do not widen `connect-src` in `next.config.mjs`.

### Verification

- [ ] `npm run build` passes.
- [ ] Config builders verified for all 5 clients × 2 transports against the previous implementation's output (fixture comparison); add unit tests only if a runner already exists, and do not add a test framework in this ticket.
- [ ] `.venv/Scripts/python.exe -m pytest -q` → 72 passed.
- [ ] Manual check against `uvicorn polygraph_mcp.api:app --port 8000`: preset stream, custom stream, receipts polling.
