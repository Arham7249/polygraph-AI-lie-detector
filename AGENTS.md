# Polygraph Agent Instructions

## Agent skills

### Issue tracker

Issues and specs are tracked as local markdown files under `.scratch/<feature-slug>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default canonical triage labels (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout (`GLOSSARY.md` and `docs/adr/` at the repo root). See `docs/agents/domain.md`.

## Development environment

- Reuse the root `.venv` (`.\.venv\Scripts\python.exe` / `.venv/bin/python`) instead of creating new virtual environments inside subagent worktrees.
- Run `ruff check polygraph_mcp demo_suite tests`, `pyright polygraph_mcp demo_suite tests`, and `pytest -v` before committing Python changes.

