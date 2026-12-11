# 03: Routing, Navigation & Deep-Linkable Views

**What to build:** Replace the single tabbed page with real routes and the new shell, without changing API behavior.

**Blocked by:** 01, 02

**Status:** todo

- [ ] App Router structure: `app/(console)/layout.tsx` (rail/topbar), `app/(console)/audit/page.tsx`, `app/(console)/receipts/page.tsx`, `app/(console)/receipts/[audit_id]/page.tsx`, `app/(console)/connect/page.tsx`; `app/page.tsx` redirects to `/audit`.
- [ ] Navigation uses `next/link` and `usePathname` for active state; browser back/forward must move between views and preserve the selected receipt via the URL.
- [ ] Receipt creation updates the session list globally (context or a small store in `app/providers.tsx`) so it appears on `/receipts` without a refetch wait.
- [ ] Onboarding notice becomes a dismissible callout on `/audit` only, remembered in `sessionStorage` (UI preference only — never secrets).
- [ ] Add not-found handling for unknown receipt ids: empty state with a link back to `/receipts`.
- [ ] Add `Cmd/Ctrl+K` command palette shell with links (Run audit, Open receipts, Open connect, Copy MCP URL); no backend actions beyond navigation/copy.
- [ ] Remove the marketing hero; add the compact masthead (one positioning line + status + primary action) per Figma.

### Security Guardrails

- [ ] Route params are treated as opaque ids; never interpolated into shell commands or `innerHTML`.
- [ ] `next.config.mjs` CSP and headers untouched.
- [ ] No operator key in the URL or storage.

### Verification

- [ ] `npm run build` passes; all five routes render.
- [ ] Direct load of `/receipts/<id>` works and survives refresh.
- [ ] 390 / 768 / 1024 / 1440 screenshots with no horizontal scroll.
- [ ] Keyboard-only navigation through rail, links, and palette.
- [ ] `.venv/Scripts/python.exe -m pytest -q` → 72 passed.
