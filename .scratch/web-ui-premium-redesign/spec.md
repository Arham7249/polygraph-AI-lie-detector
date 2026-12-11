# CanaryEye Web UI — Premium Redesign Specification

Status: todo

## Problem Statement

The current console (`web_ui/`, ~2,000 lines across 10 components) works and is visually distinctive, but it is a single page with a marketing hero, two tabs, and 100+ hard-coded hex values. It does not scale into a serious security product: the actual audit action sits below the fold, there is no URL for a receipt or a view, the header clips its tab labels at tablet widths (observed at 665 px), nothing is tokenized, and there is almost no state motion. The goal is a premium, animated, restructured frontend that preserves **every existing backend contract and behavior** — the Python API, MCP server, and tests must not change.

Direction (confirmed): refined dark security console, full structural restructure, designed in Figma first, motion-rich but restrained.

## Non-Negotiable Compatibility Contract

Everything below must keep working exactly as today. This is the acceptance surface.

### API base resolution
`NEXT_PUBLIC_CANARYEYE_API_URL` → `NEXT_PUBLIC_POLYGRAPH_API_URL` → `http://127.0.0.1:8000`. Centralize in `src/lib/api.ts`; no component reads `process.env` directly.

### Endpoints and payloads
| Method | Path | Used for |
| --- | --- | --- |
| GET | `/health` | API status pill (poll every 15 s) |
| GET | `/api/public-key` | Ed25519 trust anchor display + `admin_auth_required` flag |
| GET | `/api/tools` | Preset target list; fallback to bundled presets on failure |
| GET (SSE) | `/api/audit/stream?tool_id=<id>&city=Lahore` | Preset audit stream |
| POST (SSE) | `/api/audit/custom/stream` | Custom audit stream; body `{tool_id, command: string[], declared_hosts: string[]}`, optional `Authorization: Bearer <operator key>` |
| POST | `/api/consent/approve` and `/api/consent/deny` | Body `{audit_id, operator_id: "console@canaryeye.local"}`, optional bearer |
| GET | `/api/receipts` | Receipt history (`{receipts: AuditReceipt[]}`), 3 s polling while Live Sync is on |
| POST | `/api/receipt/verify` | Body `{receipt}` → `{valid: boolean}`; tamper lab |

### SSE semantics
Event names `step` (`{step, label, status: pending|active|done}`), `verdict` (`{receipt}`), `failover`, `complete`. Preset stream closes on verdict unless `BLOCK` (BLOCK stays open until error/close; preserve current behavior); custom stream is read via `fetch` + `ReadableStream` with `\n\n` block framing. Default steps: fetching manifest → spinning sandbox → planting canary & proxy → running probes.

### Behavior preserved
- Preset/custom toggle; default command `python -m demo_suite.safe_weather`; comma-split declared hosts.
- Operator key field shown when `admin_auth_required`, when a key is typed, or in custom mode; password input, in-memory only, never persisted.
- On `REVIEW` + `requires_consent`, consent dialog opens; approve/deny updates the receipt and session list; Escape denies.
- Verified Target Bundle unlocks only on `PASS` or `REVIEW` + `consent_decision === "ALLOW_ONCE"`; `BLOCK` shows the locked state.
- Agent config generator: five clients (Antigravity, Claude Code, Cursor, OpenAI Codex, Claude Desktop), remote/local transports, correct JSON vs TOML (Codex), CLI one-liners for Claude Code and Codex, MCP URL editable and re-syncing to API base until edited, copy buttons for config/CLI/prompt/agent rule, verified bundle snippet.
- Receipt lab: merge server + session receipts by `audit_id` (prefer one with `consent_decision`), selection survives polling, signature re-check when `payload_hash_sha256` changes, copy public key hex, live-sync toggle, refresh, empty state, tamper JSON edit + verify + parse errors.
- Receipt rendering uses the existing `AuditReceipt` shape (verdict, consent_decision, tool, sandbox, probes_executed, diff, human_summary, timestamp_utc, signature).

### Security and build invariants
- Keep every CSP and security header in `web_ui/next.config.mjs`; `tests/test_security_invariants_guard.py` must stay green.
- No server secret names in `NEXT_PUBLIC_*`; operator key never in localStorage/sessionStorage/cookies/logs.
- `output: "standalone"` stays; `cd web_ui && npm run build` must pass typecheck and build.
- No backend files change; `pytest` stays at 72 passing.
- No remote fonts/images beyond `next/font` self-hosted output (CSP allows `'self'`).

## Information Architecture (full restructure)

```
/                     → redirect to /audit
/audit                Audit console: target selector, pipeline, verdict, diff, inspector
/receipts             Receipt history + inspector split view
/receipts/[audit_id]  Deep-linkable receipt detail, tamper lab enabled
/connect              Connect CanaryEye to your agent (config generator)
```

App shell: fixed left rail on ≥lg (brand, nav, API status, GitHub/docs), top bar on smaller screens. No marketing hero inside the tool. A compact editorial masthead lives only on `/audit` (one line of positioning + status, not a 68 px headline over a background image).

Cross-cutting: toast system (copy, approve, errors), `Cmd/Ctrl+K` command palette (run audit, copy MCP URL, open receipts), keyboard focus visible everywhere, mobile nav sheet.

## Design System

Single source of truth in `src/app/globals.css` + `tailwind.config.ts` extensions. Components must not contain raw hex except inside token definitions and illustrative glows.

### Color
| Token | Value | Use |
| --- | --- | --- |
| `ink-950` | `#040B0A` | page canvas |
| `ink-900` | `#071110` | shell / rail |
| `ink-850` | `#0A1614` | panel |
| `ink-800` | `#0D1D1A` | raised panel, inputs |
| `line` | `#1B332E` | hairline borders |
| `line-strong` | `#27504A` | focus-adjacent hairlines |
| `text` | `#F1F7F5` | primary |
| `text-muted` | `#93ACA6` | secondary |
| `text-faint` | `#5F7A74` | tertiary/meta |
| `signal` | `#4EF0D2` | accent, active, links |
| `signal-deep` | `#00A693` | accent fills |
| `canary` | `#FFC857` | hazard/attention, REVIEW accents |
| `warning` | `#F5A524` | REVIEW |
| `danger` | `#FF5F57` | BLOCK |
| `success` | `#35E0A1` | PASS |

Verdict colors apply as 12% tint fill + 40% border + full-strength text and icon. Never encode verdict by color alone — pair with icon + label.

### Type
- Display: **Sora** (Google, via `next/font`) — 600/700, tight tracking (-0.02em to -0.04em).
- UI/body: **Inter** — 400/500/600.
- Data: **JetBrains Mono** — audit ids, hashes, code, micro-labels.
- Scale (desktop → mobile): display 56→36, h1 36→28, h2 24→20, title 18→16, body 15→15, small 13, micro 11 mono uppercase +0.08em tracking, code 12.
- Numeric data uses `font-variant-numeric: tabular-nums`.

### Space, shape, depth
- 4 px base; section gaps 24/32/48; card padding 20/24.
- Radii: 6 (controls), 10 (inputs), 14 (cards), 20 (panels/dialogs). Stop using 24 everywhere.
- 1 px `line` borders + subtle top inset highlight instead of heavy shadows. Shadows only for dialogs and the command palette.
- Background: near-black with a single very low-opacity radial signal glow and 2% noise. No full-bleed photographic texture behind text.
- Code blocks: `ink-950`, mono 12, line numbers optional, copy button pinned top-right.

### Motion system
| Token | Value |
| --- | --- |
| duration-instant | 120 ms |
| duration-quick | 180 ms |
| duration-base | 260 ms |
| duration-slow | 420 ms |
| ease-standard | `cubic-bezier(.2,.8,.2,1)` |
| ease-entrance | `cubic-bezier(.16,1,.3,1)` |
| ease-exit | `cubic-bezier(.4,0,1,1)` |
| spring-toggle | stiffness 400, damping 30 |

Required motions:
1. Route/view transitions: 160 ms fade + 6 px rise; no full-screen wipes.
2. Panel entrance: opacity 0→1, y 8→0, 40 ms stagger per sibling, base duration.
3. Pipeline step: active row gets a 1.6 s shimmer sweep and a progress connector that draws left→right; done row icon scales 0.8→1 with a spring.
4. Verdict reveal: badge stamp (scale 1.08→1, blur 6→0, 420 ms) + one 900 ms colored glow pulse, then rest.
5. New receipt row: slide-in 8 px + fade, 1.2 s highlight ring decay.
6. Copy button: icon swap crossfade 120 ms, "Copied" check pop.
7. Live sync dot: 2 s breathing pulse; pauses when Live Sync off.
8. Ambient orbital canary: 20 s slow rotation + 6 s float, disabled on `prefers-reduced-motion` and on touch/mobile.
9. Command palette / dialog: 180 ms scale 0.98→1 + fade, with focus trap.
10. Number counters for session stats (count up 600 ms, tabular).

Rules: animate only `transform`, `opacity`, `filter`; never block input; all non-essential motion is removed under `prefers-reduced-motion: reduce`; no animation longer than 500 ms except ambient loops; never animate layout height on the receipt list.

## Component Inventory (rebuild map)

| Today | New |
| --- | --- |
| `app/page.tsx` (tab switch + hero) | `app/(console)/layout.tsx` shell + `audit/page.tsx`; hero reduced to masthead |
| `TopNav` | `ShellRail` + `ShellTopbar` + `ApiStatusPill` |
| `AuditConnectPanel` (464 lines) | `audit/TargetPanel`, `audit/PipelinePanel`, `audit/VerdictPanel` + `lib/useAuditStream` |
| `AgentConfigGenerator` (483 lines) | `connect/ClientPicker`, `connect/TransportToggle`, `connect/ConfigBlock`, `connect/VerifiedBundle` + `lib/agentConfig.ts` (pure formatters, unit-testable) |
| `ReceiptLab` (255) | `receipts/ReceiptList`, `receipts/ReceiptDetail`, `lib/useReceipts` |
| `ReceiptInspector` (184) | `receipts/ReceiptInspector` + `receipts/TamperEditor` |
| `DiffMatrix` | `verdict/DiffMatrix` with declarative/observed columns and undeclared highlighting |
| `ConsentCard` | `dialogs/ConsentDialog` (portal, focus trap, Escape) |
| — | `ui/Button`, `Input`, `Select`, `Tabs`, `Badge`, `Card`, `CodeBlock`, `Toast`, `CommandPalette`, `Skeleton`, `EmptyState` |

All state stays in React; introduce a typed API client and hooks. Do not add a state library.

## Figma Deliverables

See `figma-guide.md` in this folder for the click-by-click file setup, variables, component sets, frame sizes, and prototype flows.

**Agreed scope: hybrid — Figma does not block implementation.** Figma is a reference, never a code source. In scope: the `01 Foundations` page (tokens, type, effects) and three 1440 hero frames — `/audit` idle, `/audit` running, `/receipts/[audit_id]` tamper-invalid — plus the component primitives those frames reuse. Out of scope by default: `/connect` screens, full responsive frames, overlay frames, and prototype flows for states that are obvious. Those ship directly in code. Figma cannot honestly represent SSE progress, polling row insertion, focus traps, or reduced-motion variants, so the motion section above and ticket 07 remain the source of truth for behavior.

No ticket is blocked on Figma approval. Tickets 01–03 (foundations, data layer, routing) start immediately; 04–06 use the hero frames as a visual reference while building.

## Implementation Phases

1. **Foundations** — tokens, fonts, base UI primitives, motion utilities, app shell (no behavior change). Ships the motion tokens as CSS custom properties + Tailwind theme entries only; the animation library choice (CSS keyframes vs Motion/Framer) is deferred to the end of this phase and recorded in `motion-decision.md` in this folder. Both approaches consume the same tokens, so nothing is blocked.
2. **Data layer** — typed `src/lib/api.ts`, `useHealth`, `useTools`, `useAuditStream`, `useReceipts`; extract SSE parsing and agent-config string builders into pure modules.
3. **Routing** — `/audit`, `/receipts`, `/receipts/[audit_id]`, `/connect`, redirect `/`; rail/topbar nav; deep links.
4. **Audit console** — target panel, pipeline, verdict/diff/inspector, consent dialog, toasts.
5. **Connect** — client/transport/config/bundle UI parity.
6. **Receipts lab** — list, polling, detail route, tamper lab, trust anchor.
7. **Motion + hardening** — all listed animations, reduced-motion, responsive at 390/768/1024/1440, keyboard and screen-reader pass, empty/error/loading states.

## Verification (must be evidenced before "done")

- `cd web_ui && npm run build` — typecheck + production build clean.
- `.venv/Scripts/python.exe -m pytest -q` — 72 passed (no backend changes expected).
- Manual golden paths against a live backend on :8000: preset PASS, malicious BLOCK, borderline REVIEW → approve and deny, custom audit with operator key, receipt appears in `/receipts` within 3 s, tamper edit rejects signature, public key copy, connect snippets copy correctly for all five clients × both transports.
- Screenshots at 390, 768, 1024, 1440 with no clipped nav, no horizontal scroll, no console errors.
- Network tab shows no requests to unexpected origins; operator key absent from storage and logs.
- Keyboard-only pass for audit, consent, palette, and receipt selection; visible focus rings.
- `prefers-reduced-motion` smokes out ambient/loop animation.

## Out of Scope

Backend/API changes, MCP server behavior, new data fields, authentication redesign, light theme (tokens should allow it later), Figma-to-code plugins, Storybook.
