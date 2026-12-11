# Designing CanaryEye in Figma — Step-by-Step Guide

Companion to `spec.md`. Target: a premium, animated security console. Work in this order — foundations before screens, screens before prototypes. Budget roughly 12–16 focused hours for the **full** guide; the agreed hybrid scope below is **5–6 hours**.

---

## Scope decision (agreed): hybrid

Figma is a **reference**, not a code generator. Nothing in this file is a hard gate on implementation.

**Required (do these, ~5–6 h)**
- `01 Foundations`: variables, type styles, effect styles, vibe board (§0–§3). This is where the token set gets committed.
- `Components` page: only the primitives that screens reuse — Button, Input/Select, SegmentedControl, Tabs, Badge, Card, CodeBlock, CopyButton, Shell rail/topbar, StatusPill, StepRow, ReceiptRow, VerdictBadge (§4.1, §4.2, and the product-specific pieces in §4.5).
- Three hero frames at 1440 only: `/audit` **idle**, `/audit` **running**, `/receipts/[audit_id]` **tamper-invalid** (§5.1, §5.3). These are the states worth arguing about visually.

**Optional (do only if a decision is genuinely unclear)**
- `/receipts` list-detail composition (§5.2), `/connect` (§5.4), the remaining responsive frames (§5.5), overlay frames (§5.6), prototype flows where the end state is obvious (§6).
- Build these directly in code instead. Forms, tab matrices, and code-block layouts are faster to get right in JSX than in Figma, and they must survive real content (long MCP URLs, 64-char hex, TOML blocks).

**Never in Figma** — SSE-driven progress, polling row insertion, prefers-reduced-motion variants, focus-trap behavior, clipboard timing. `spec.md` §Motion system and ticket 07 are the source of truth for those; Figma cannot represent them honestly.

**Rule of thumb:** if you find yourself drawing a state you could write in 20 minutes of JSX, stop and write the JSX.

---

## 0. File setup (30 min)

1. New file: **“CanaryEye — Signal Console v2”**. Delete the default page.
2. Create pages, in order:
   - `00 Cover`
   - `01 Foundations`
   - `02 Components`
   - `03 Screens / Desktop`
   - `04 Screens / Responsive`
   - `05 Prototype`
   - `06 Handoff`
3. Turn on **Variables** (right panel → Local variables) and **Auto layout** defaults.
4. In `01 Foundations`, create layout guides:
   - Desktop frame **1440 × auto**, 12 columns, margin **40**, gutter **24**.
   - Tablet **768**, 8 columns, margin 24, gutter 16.
   - Mobile **390**, 4 columns, margin 20, gutter 12.
5. Use **only** the tokens below. If you need a new value, add it to the variables collection first — same rule the code will follow.

Premium is mostly discipline: one accent, generous negative space, hairlines instead of boxes, and motion that explains state.

---

## 1. Variables (45 min)

Create one **Color** collection with modes `Dark` (ship it) and `Light` (stub for later), then a **Number** collection for space/radius, and a **String** collection for motion.

### Color variables (name them exactly like this)
```
color/canvas        #040B0A
color/shell         #071110
color/panel         #0A1614
color/raised        #0D1D1A
color/line          #1B332E
color/line-strong   #27504A
color/text          #F1F7F5
color/text-muted    #93ACA6
color/text-faint    #5F7A74
color/signal        #4EF0D2
color/signal-deep   #00A693
color/canary        #FFC857
color/warning       #F5A524
color/danger        #FF5F57
color/success       #35E0A1
color/focus         #4EF0D2 (2px ring, 2px offset)
```

Derived fills (make these variables too, so tints stay consistent):
```
color/signal-12     #4EF0D2 at 12%
color/danger-12     #FF5F57 at 12%
color/warning-12    #F5A524 at 12%
color/overlay       #040B0A at 72%
```

### Numbers
`space/1=4, 2=8, 3=12, 4=16, 5=20, 6=24, 8=32, 10=40, 12=48, 16=64`
`radius/control=6, input=10, card=14, panel=20, pill=999`
`stroke/hairline=1`

### Strings
`motion/instant=120ms`, `motion/quick=180ms`, `motion/base=260ms`, `motion/slow=420ms`,
`motion/ease-standard=cubic-bezier(.2,.8,.2,1)`, `motion/ease-entrance=cubic-bezier(.16,1,.3,1)`.

---

## 2. Type styles (30 min)

Fonts (all free, and all self-hostable in code):
- Display: **Sora** 600/700
- UI/body: **Inter** 400/500/600
- Data: **JetBrains Mono** 400/500

Create text styles:

| Style | Font | Size / Line | Tracking |
| --- | --- | --- | --- |
| `display/56` | Sora 600 | 56 / 60 | -2% |
| `display/44` | Sora 600 | 44 / 48 | -1.8% |
| `h1/36` | Sora 600 | 36 / 42 | -1.5% |
| `h2/24` | Sora 600 | 24 / 30 | -1% |
| `title/18` | Inter 600 | 18 / 26 | -0.5% |
| `body/15` | Inter 400 | 15 / 24 | -0.2% |
| `body/15-strong` | Inter 600 | 15 / 24 | -0.2% |
| `small/13` | Inter 400 | 13 / 20 | 0 |
| `micro/11` | JetBrains Mono 500 | 11 / 14 | +8%, uppercase |
| `code/12` | JetBrains Mono 400 | 12 / 20 | 0 |

Use `micro/11` for section eyebrows and field labels. Use `code/12` for every hash, id, hostname, command, and JSON block.

### Effect styles
- `glow/signal` — drop shadow 0 0 48, #4EF0D2 at 10% (ambient art only).
- `shadow/dialog` — 0 24 64 #000000 at 55%.
- `inner-highlight` — inner shadow 0 1 0 #FFFFFF at 4% (top edge on cards).

---

## 3. Foundations page: build the “vibe board” (45 min)

Design one 1440-wide frame containing:
1. A **background specimen**: near-black with one large radial signal glow (top right, 12% opacity) and a fine 1 px grid at 3% opacity. No photographic texture behind text.
2. The **type ramp** and **color swatches** using variables, with contrast notes (`text-muted` on `panel` passes AA at 13 px+; `text-faint` is meta-only).
3. A **card anatomy** breakdown: `panel` fill, 1 px `line`, `inner-highlight`, 20 radius, 24 padding, 8 px label→value gap.
4. A **verdict trio**: PASS / REVIEW / BLOCK pills on all surfaces — always icon + text, never color alone.
5. A **motion strip**: 4 small frames labeled with the tokens — entrance, step-active, verdict stamp, receipt arrival. These become your Figma Smart Animate reference frames.

---

## 4. Components page (3–4 hours)

Build every component as a **component set** with variants and component properties. Use auto layout everywhere; no detached text boxes.

### 4.1 Shell
- `Shell/Rail` — 240 wide, `shell` fill, right hairline. Items: brand lockup (mark + name + `micro` “MCP LIE DETECTOR”), nav items (Audit, Receipts, Connect), spacer, API status pill, docs link.
- `NavItem` — variants `Default`, `Hover`, `Active`, `Focus`; 36 height, 10 radius, 16 icon, 14 label; active = `raised` fill + signal icon + left 2 px signal bar.
- `Shell/Topbar` — mobile/tablet: brand, status pill, menu button; 56 height, hairline bottom.
- `ApiStatus` — variants `Checking`, `Online`, `Offline`; mono 11, dot 6 px; Offline shows Retry.

### 4.2 Controls
- `Button` — variants: `Primary` (signal fill, ink text), `Secondary` (raised fill + line), `Ghost` (text only), `Danger` (danger-12 + danger border); sizes `S/M/L`; states `Default/Hover/Pressed/Focus/Disabled/Loading`. Loading keeps width fixed and swaps label for a 14 px spinner.
- `Input` — variants `Default/Focus/Filled/Error/Disabled`; 40 height, 10 radius, `raised` fill; label `micro/11` above; helper text `small/13`.
- `Select` — same shell, chevron right, value in `code/12` when it is an identifier.
- `SegmentedControl` — 2–5 options (Preset/Custom, Remote/Local). Container `canvas` fill, 6 radius, 4 padding; active thumb `signal-deep` fill or `raised`, animated 180 ms.
- `Tabs` — for client picker and receipt filters; underline variant, 2 px signal underline 260 ms.
- `Switch` — 36 × 20, 180 ms thumb travel (Live Sync).

### 4.3 Data display
- `VerdictBadge` — variants `PASS/REVIEW/BLOCK`, sizes `S/M/L`; icon + mono uppercase label; tint fill, tint border.
- `StatTile` — label `micro`, value `h2/24` tabular, delta/detail `small`.
- `ReceiptRow` — 72 height; row 1: tool id mono + source chip + verdict badge right; row 2: audit id + provider · timestamp. Variants `Default/Hover/Selected/New`.
- `StepRow` — 64 height; index bubble, label, status text; variants `Pending/Active/Done`. Active gets a 1 px signal ring and shimmer capsule; Done gets filled signal bubble with check.
- `DiffColumn` — declared vs observed host chips; `Undeclared` chip variant in danger-12.
- `KeyValue` — label `small` muted left, mono value right, 28 row height, hairline separators.
- `EmptyState` — icon 24, title `title/18`, one sentence `small`, one action.
- `Skeleton` — 3 shimmer bars, 1.8 s loop.

### 4.4 Code and composition
- `CodeBlock` — header (`micro` filename/path left, copy button right), body `code/12` on `canvas`, 14 radius, full-bleed inside cards, max height 320 with fade at the bottom. Variants `JSON/TOML/Bash`.
- `CopyButton` — variants `Default/Copied`; 120 ms icon crossfade, check pop.
- `Card` — `panel`, hairline, 14 radius, 20–24 padding; variants `Flat/Raised/Accent`.
- `PanelHeader` — icon 18 + `h2/24` + optional step number in `micro` right.
- `Toast` — success/error/info, 320 wide, bottom right on desktop, bottom full-width on mobile.
- `ConsentDialog` — 560 wide, `panel`, canary icon in warning-12 square; key/value block; Deny (danger) and Approve (primary) actions.
- `CommandPalette` — 640 wide, 60% overlay, search input, grouped results, keyboard hint footer.
- `TrustAnchor` — key icon, “Ed25519 Trust Anchor”, key id chip, truncated hex, copy action.

### 4.5 Product-specific
- `TargetCard` — Preset/Custom segmented control, registered target select with shield icon, description, operator key field (password), Run Audit button full width.
- `PipelinePanel` — header, state line (`AWAITING AUDIT` / `RUNNING PROBES` / `VERDICT: BLOCK`), four `StepRow`s, closing hint.
- `ClientCard` — five client tabs, transport segmented control, config path mono line, `CodeBlock`s, “Try it” prompt card, agent rule, verified bundle section.
- `TamperEditor` — editable code block with warning border, Verify / Reset actions, parse-error banner, result banner (valid/invalid).

Name layers like the code will name components (`audit/target-panel`, `receipts/receipt-row`) so handoff maps 1:1.

---

## 5. Screens (4–5 hours)

Design at 1440 first. Every screen: shell + content grid + consistent 32 px section spacing.

### 5.1 `/audit` — Audit console
```
Shell rail | Masthead: "Verify before you connect." (display/44) + status + "New audit" ghost
           | Row 1: TargetCard (5 cols) | PipelinePanel (7 cols)
           | Row 2 (after verdict): VerdictPanel (verdict badge, human summary, 4 stat tiles)
           | Row 3: DiffMatrix (declared vs observed) | ReceiptInspector (collapsed tabs: Summary / JSON / Tamper)
```
- Run state: button becomes Loading, pipeline rows animate through Active → Done, barrier line fills.
- REVIEW: consent dialog over a 60% dimmed canvas.
- BLOCK: verdict panel takes danger tint, run button becomes “Audit another target”.
- Add a compact “Recent audits” strip at the bottom with 3 `ReceiptRow`s.

### 5.2 `/receipts` — History + inspector — *optional, code-first is fine*
- Left column 5/12: TrustAnchor card, Live Sync control, filter chips (All/PASS/REVIEW/BLOCK), scrollable `ReceiptRow` list with `New` highlight.
- Right column 7/12: selected receipt header (tool, verdict, timestamp), tabs `Overview / JSON / Verify`, diff grid, signature block, copy/verify actions.
- No selection: `EmptyState` with “Run your first audit”.

### 5.3 `/receipts/[audit_id]`
Same inspector, full width, with a back link, tamper editor open by default, and the raw receipt as the hero artifact.

### 5.4 `/connect` — *skip by default; build in code*
- Header: “Connect CanaryEye to your agent.” + transport segmented control.
- Client tabs row; config path line; two-column: config+CLI blocks (7) and try-it prompt + agent rule (5).
- Verified bundle state: locked (lock icon + reason) / unlocked (signal-tinted header + bundle `CodeBlock`).
- “Copy MCP URL” and “Copy test prompt” buttons.

### 5.5 Responsive frames — *optional; only 390 for the audit console*
- **1024:** rail collapses to icon rail with tooltip labels.
- **768:** topbar + sheet nav; audit panels stack target → pipeline → verdict; receipts list above detail.
- **390:** single column, 20 margin, run button sticky to the bottom above safe area, code blocks horizontally scroll with visible fade, dialogs become bottom sheets.
- Draw the three broken states explicitly: API offline, empty receipts, BLOCK verdict.

### 5.6 Overlays
Design command palette open, consent dialog, toast stack, and mobile nav sheet as separate 1440 frames so they can be prototyped.

---

## 6. Prototype page (1–2 hours) — *optional; do flows 1–3 only if motion needs sign-off*

Set up five flows, each starting from a frame copy. Use **Smart Animate** with the spec’s durations; mirror the easing as closely as Figma allows (`Ease out` cubic for entrances). For loops, use **After delay** with `While hovering` where needed.

1. **Golden path** — run safe audit: click Run → pipeline steps activate in sequence (350 ms apart) → verdict stamp (420 ms) → diff/inspector appear.
2. **Blocked path** — malicious target: steps fast-forward, verdict panel turns danger, bundle shows locked.
3. **Consent path** — borderline target: consent dialog scales 0.98→1 + fade 180 ms; Deny and Approve both resolve; dialog exits 140 ms.
4. **Receipts path** — switch to Receipts, live-sync dot pulses, new row slides in 8 px, select it, edit JSON, Verify → invalid banner.
5. **Connect path** — switch client tabs, toggle transport, copy button flips to “Copied” for 1.2 s.

Prototype notes:
- Keep every transition under 420 ms except ambient loops.
- Use **Interactive components** for Button, CopyButton, NavItem, StepRow, ReceiptRow.
- Do not prototype scroll-linked parallax; it will not survive handoff faithfully.
- Record a 20–30 s Loom/MP4 of the golden path for review.

---

## 7. Review checklist for the Foundations page and the three hero frames (30 min)

Applies to the in-scope deliverables only. It is a quality bar for the frames, not a gate — tickets 01–03 are independent of this file.

- [ ] Every screen uses variables only (check with “Select all → inspect” for detached colors).
- [ ] All components auto-layout, resizing set (`Fill`/`Hug`), no fixed heights except rows/controls.
- [ ] Nav and tabs never clip at 665 / 768 / 1024 widths.
- [ ] Text contrast: body ≥ 4.5:1, large display ≥ 3:1, `text-faint` used only for meta.
- [ ] Verdict states distinguishable without color (icon + label).
- [ ] Focus ring drawn on all interactive components.
- [ ] Empty, loading, offline, error states exist for every panel.
- [ ] Mobile sticky action does not cover the last row.
- [ ] Code blocks show real content (safe-weather, malicious-weather, MCP JSON, Codex TOML).
- [ ] All motion frames labeled with token names from the spec.

---

## 8. Handoff map (Figma → code)

Reminder: hand off **tokens and component structure**, not pixel coordinates. Match the token names exactly and the code will land within a few px on its own.

| Figma | Code |
| --- | --- |
| Variables | `src/app/globals.css` custom properties + `tailwind.config.ts` theme |
| Text styles | Tailwind `fontSize`/`fontFamily` extensions or component classes |
| `Button`, `Input`, `Card`, `Badge` | `src/components/ui/*` |
| `Shell/Rail`, `ApiStatus` | `src/components/shell/*` |
| `TargetCard`, `PipelinePanel`, `VerdictPanel` | `src/components/audit/*` |
| `ReceiptRow`, `ReceiptInspector`, `TamperEditor` | `src/components/receipts/*` |
| `ClientCard`, `CodeBlock` | `src/components/connect/*` |
| Motion tokens | `src/lib/motion.ts` (durations/easings) + CSS keyframes |
| Screens | `src/app/(console)/{audit,receipts,connect}/page.tsx` |

Export icons as SVG (or reuse `lucide-react` equivalents); export no raster assets except the canary mark, and give it light/dark-safe variants.

Sequencing: tickets **01–03** start immediately and do not depend on this file. The Foundations page should land before the polish pass so tokens have one source; the three hero frames are compared against during tickets **04–06**, but neither blocks their start. Nothing here gates a merge — `npm run build` and the pytest suite do.
