# CanaryEye Agent Instructions

## Checks

Run these before claiming a change is done, and report the command and its result.

- Python: `.venv/Scripts/python.exe -m pytest -q` on Windows, `.venv/bin/python -m pytest -q` elsewhere (61 tests, ~115s). The suite runs offline; `GROQ_API_KEY` is optional and the deterministic static-probe fallback is the path without it.
- Web UI: `cd web_ui && npm run build` (TypeScript check plus production build).
- CI runs both on every push and pull request. When local and CI disagree, CI is authoritative.

## Agent skills

Workflow skills (Matt Pocock's set) live at `.claude/skills/`, one directory per skill with a `SKILL.md`. Read `.claude/skills/<name>/SKILL.md` directly when your harness does not offer the skill, and resolve its bundled `agents/`, `scripts/` and reference files relative to its own directory.

Highest-traffic: **`grill-me`** (stress-test a plan before coding), **`tdd`** (test-first red-green-refactor against `tests/`), **`code-review`** (parallel review of working-tree changes), **`retro`** (end-of-session retrospective). **`ask-matt`** routes when unsure which workflow fits.

### Issue tracker

Issues and specs are tracked as local markdown files under `.scratch/<feature-slug>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default canonical triage labels (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout (`GLOSSARY.md` and `docs/adr/` at the repo root). See `docs/agents/domain.md`.
