# 04: Audit Console Rebuild

**What to build:** Rebuild the connect-and-audit workflow as the `/audit` console: target panel, animated pipeline, verdict panel, diff matrix, inspector, consent dialog, and toasts.

**Blocked by:** 01, 02, 03. Figma `/audit` idle + running frames are a **non-blocking** visual reference — start in code and compare against them before the polish pass.

**Status:** todo

- [ ] `audit/TargetPanel`: Preset/Custom segmented control, preset select fed by `/api/tools` with fallback list and description, custom tool id / stdio command / declared hosts inputs, operator key field (password, shown when `admin_auth_required` or custom), Run Audit button with running state.
- [ ] `audit/PipelinePanel`: four default steps, active shimmer, drawn connector, done check, state line (`AWAITING AUDIT` / `RUNNING PROBES` / `VERDICT: <x>`), failure state when the stream errors.
- [ ] `audit/VerdictPanel`: verdict badge, human summary, stat tiles (probes executed, declared vs observed hosts, canary exfiltrated), next actions (Audit another, View receipt).
- [ ] Reuse `DiffMatrix` and `ReceiptInspector` with new styling; keep the tamper lab available only on receipt views.
- [ ] `dialogs/ConsentDialog`: portal, focus trap, Escape denies, busy state, Approve Once / Deny & Block wired to `/api/consent/*`; announce with `role="dialog"` + labelled title.
- [ ] Toast on stream failure and on consent decision; inline error stays for form/API errors.
- [ ] Preserve the exact preset query `?tool_id=…&city=Lahore` and custom body shape.

### Security Guardrails

- [ ] Preserve the API-key header behavior and never log the key.
- [ ] Consent actions still require the operator key when the backend reports `admin_auth_required`.
- [ ] No raw HTML injection of receipt fields; render as text only.
- [ ] Keep CSP/headers and the security invariant tests green.

### Verification

- [ ] `npm run build` passes.
- [ ] Live checks: safe → PASS, malicious → BLOCK, borderline → REVIEW → approve (receipt shows `ALLOW_ONCE`) and deny.
- [ ] Oversized/invalid custom command surfaces a readable error without crashing the UI.
- [ ] `.venv/Scripts/python.exe -m pytest -q` → 72 passed.
