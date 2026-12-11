# 06: Receipts Lab Rebuild

**What to build:** Rebuild `/receipts` and `/receipts/[audit_id]`: trusted receipt history, split inspector, deep links, and the Ed25519 tamper lab.

**Blocked by:** 01, 02, 03. Figma `/receipts/[audit_id]` tamper-invalid frame is a **non-blocking** visual reference; the `/receipts` list-detail composition is designed in code.

**Status:** todo

- [ ] Trust anchor card from `/api/public-key`: key id, truncated hex, copy-hex action, and `admin_auth_required` surfacing only where relevant.
- [ ] History list: server + session merge by `audit_id` (prefer the entry with `consent_decision`), Live Sync toggle (3 s poll), manual refresh, verdict filter chips, `New` highlight for rows added while mounted, empty state.
- [ ] `/receipts/[audit_id]` selects by id, survives refresh, and falls back to a not-found empty state.
- [ ] Inspector: overview (tool, sandbox, probes, timestamp, human summary), diff grid with undeclared hosts highlighted, signature block (algorithm, key id, payload hash, sig truncated with copy), verify action.
- [ ] Tamper lab: edit raw JSON, parse errors surfaced inline, Verify posts `{receipt: parsed}` to `/api/receipt/verify`, result shows valid/invalid distinctly, reset restores the server receipt.
- [ ] Selection updates when `payload_hash_sha256` changes after consent decisions; never silently lose the user’s selection.
- [ ] Responsive: list above detail on mobile; detail as a full-height panel; code blocks scroll horizontally with a fade.

### Security Guardrails

- [ ] Render all receipt text as text nodes; no `dangerouslySetInnerHTML`.
- [ ] Verification requests go only to the configured API base; do not cache receipts in `localStorage`.
- [ ] Keep CSP/headers and the invariant test green.

### Verification

- [ ] `npm run build` passes.
- [ ] Live: audit → receipt appears in the list within 3 s; deep link opens it; tamper edit → invalid; reset → valid; approve a REVIEW → `consent_decision` appears in the list without manual refresh.
- [ ] `.venv/Scripts/python.exe -m pytest -q` → 72 passed.
