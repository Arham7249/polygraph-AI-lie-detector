# 01: Design Foundations, Tokens & App Shell

**What to build:** Replace the ad-hoc inline styles with a tokenized design system and the new application shell (left rail + mobile topbar), matching the token list in `spec.md` (the Figma Foundations page is drawn from the same list). No behavior changes in this ticket.

**Blocked by:** None. The Figma `01 Foundations` page is drawn in parallel from the same token list in `spec.md` — neither blocks the other. Do not wait on Figma to start this ticket.

**Status:** todo

- [ ] Add the color, spacing, radius, and motion tokens to `web_ui/src/app/globals.css` and extend `tailwind.config.ts` with semantic names (`ink-950`, `panel`, `line`, `signal`, `canary`, `danger`, `success`, …). Remove the old `--pg-*` names after migration.
- [ ] Swap fonts to Sora (display), Inter (UI), JetBrains Mono (data) via `next/font/google`, keeping self-hosting and the existing CSP.
- [ ] Add ambient background primitives: radial signal glow + 3% grid + 2% noise, all CSS-only, no new raster asset.
- [ ] Create `src/components/ui/`: `Button`, `Input`, `Select`, `SegmentedControl`, `Tabs`, `Badge`, `Card`, `CodeBlock`, `CopyButton`, `Skeleton`, `EmptyState`, `Toast`. Variants and states per the Figma component sets.
- [ ] Create `src/components/shell/`: `Rail`, `Topbar`, `NavItem`, `ApiStatusPill`; responsive collapse at `lg` and a mobile sheet.
- [ ] Add `src/lib/motion.ts` with duration/ease tokens and a `prefers-reduced-motion` helper. Export tokens as CSS custom properties too, so either animation approach can consume them.
- [ ] Deferred decision: pick CSS keyframes + Tailwind vs Motion (Framer Motion) at the **end** of this ticket and record the choice, bundle-size delta, and `"use client"` cost in `.scratch/web-ui-premium-redesign/motion-decision.md`. Do not add an animation dependency as part of this ticket.
- [ ] Keep `app/layout.tsx` metadata, `dark` class, and selection styling consistent with the new tokens.

### Security Guardrails

- [ ] Keep every header in `web_ui/next.config.mjs`; CSP must still restrict `font-src`, `img-src`, `connect-src` to the current allowlist (self-hosted fonts only).
- [ ] No server secret names in `NEXT_PUBLIC_*`; `tests/test_security_invariants_guard.py` stays green.
- [ ] No new runtime dependency for styling; Tailwind v3.4 remains.

### Verification

- [ ] `cd web_ui && npm run build` passes.
- [ ] `.venv/Scripts/python.exe -m pytest -q` → 72 passed.
- [ ] Shell screenshots at 390 / 768 / 1024 / 1440 with no clipped nav.
- [ ] Record exact command output under `## Comments` before setting `Status: done`.
