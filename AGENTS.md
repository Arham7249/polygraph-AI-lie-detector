# Polygraph Agent Instructions

## Agent skills

### Issue tracker

Issues and specs are tracked as local markdown files under `.scratch/<feature-slug>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default canonical triage labels (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout (`GLOSSARY.md` and `docs/adr/` at the repo root). See `docs/agents/domain.md`.

### Installed workflow skills

Use these globally installed skills (`~/.gemini/config/skills/`) when matching workflows arise:

- **`grill-me` / `grilling`**: Stress-test a new plan, feature idea, or architectural change before coding.
- **`grill-with-docs`**: Same interactive design interview, updating `GLOSSARY.md` and `docs/adr/` as decisions are resolved.
- **`domain-modeling`**: Define or refine canonical terms in `GLOSSARY.md` and record decisions in `docs/adr/`.
- **`perfect-docs`**: Audit or restructure documentation (`README.md`, `docs/`, `architecture.md/`) so examples match the code.
- **`tdd`**: Build new features or bug fixes test-first (`red-green-refactor`) against `tests/`.
- **`diagnosing-bugs`**: Run a structured diagnosis loop for failing tests, runtime errors, or performance regressions.
- **`code-review`**: Review branch or working-tree changes in parallel against coding standards and `.scratch/` specs.
- **`retro`**: Conduct an end-of-session retrospective to improve agent navigation, checks, and repo instructions.
- **`ask-matt`**: Route to the right workflow skill when unsure which one fits the current task.
