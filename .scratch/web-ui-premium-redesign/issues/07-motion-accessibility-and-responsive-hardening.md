# 07: Motion, Accessibility, Responsive Hardening & Final Validation

**What to build:** Implement the motion system from the spec, harden accessibility and responsiveness, and validate the finished frontend end-to-end.

**Blocked by:** 04, 05, 06

**Status:** todo

- [ ] Motion utilities: route/view transition (160 ms fade + 6 px rise), panel entrance with 40 ms stagger, step shimmer + connector draw, verdict stamp (420 ms), new-receipt slide + highlight decay, copy crossfade, live-sync breathing dot, command palette/dialog scale in.
- [ ] Ambient art: single orbital canary mark with 20 s rotation and 6 s float; remove on touch/mobile and under reduced motion.
- [ ] `prefers-reduced-motion: reduce` removes all non-essential animation, including shimmer, float, pulse, and counters.
- [ ] Accessibility: semantic landmarks, `aria-current` on nav, tablist/tab/tabpanel semantics for tabs, visible focus rings on every control, dialog focus trap + restore focus, `aria-live="polite"` for pipeline status and toast region, labels tied to inputs, `aria-label` for icon-only buttons.
- [ ] Responsive: verify 390/768/1024/1440; icon rail at 1024; nav sheet at <768; sticky run action on mobile; no clipped labels or horizontal page scroll; tables/code scroll internally.
- [ ] Performance: no layout thrash in polling; memoize receipt rows; keep bundle reasonable (report first-load size); GPU-only animations.
- [ ] Empty/loading/error states for health, tools, audit stream, receipts, verification, and copy.

### Security Guardrails

- [ ] CSP and security headers in `web_ui/next.config.mjs` remain; no new external origins.
- [ ] No secrets in client bundle, `NEXT_PUBLIC_*`, storage, or logs.
- [ ] `tests/test_security_invariants_guard.py` and `test_production_hardening.py` pass.

### Verification (all must be evidenced)

- [ ] `cd web_ui && npm run build` — typecheck + production build clean; record first-load JS.
- [ ] `.venv/Scripts/python.exe -m pytest -q` → 72 passed.
- [ ] Live golden paths with backend on :8000 (PASS, BLOCK, REVIEW approve/deny, custom audit, receipt sync, tamper verify).
- [ ] Screenshots at 4 widths; browser console clean; no failed requests to unexpected origins.
- [ ] Keyboard-only pass: audit → consent → receipt → palette → verify.
- [ ] Reduced-motion screenshot/video confirms ambient motion is off.
- [ ] Post the exact commands and results under `## Comments`, then set `Status: done`.
