# Spec: Agent guardrails and honest documentation

**Status:** ready-for-agent

## Problem Statement

This repo's Python suite (27 tests) passes in ~75 seconds, but nothing runs it automatically: `.github/workflows/` exists and is empty, there is no pre-commit config, and `AGENTS.md` never names a check command. A session that validates Polygraph against live traffic can therefore finish without ever executing the suite, and a regression in the audited code ships silently.

Three smaller environment problems surfaced in the same session:

- The live-traffic harness that produced the real-data evidence lives in a temp directory and will be wiped, so the next validation run starts from zero.
- The sandbox specification in `architecture.md/` describes telemetry the code does not collect (HTTPS body capture, arbitrary file access), which turns known limits into apparent bugs.
- `AGENTS.md` claims the harness will surface every installed skill, which was not true in the session that produced this spec, and it pays for a 42-skill catalogue on every turn.

## Solution

Give the repo one guardrail that actually runs (CI: pytest + web build), and put the commands it runs one pointer away in `AGENTS.md`. Then make the documentation match the code: state what telemetry really covers, ship the live-smoke harness inside the repo, and replace the misleading skill-loading claim with a fallback that works in any harness.

## User Stories

1. As a contributor opening a pull request, I want pytest and the web build to run on every push and PR, so that a broken change is caught before merge.
2. As a contributor whose change breaks a test, I want CI to show the failing test name and output, so that I can fix it without reproducing locally first.
3. As an agent starting a task, I want `AGENTS.md` to name the exact check commands and their runtime, so that I verify before claiming done instead of inventing ad-hoc harnesses.
4. As an agent working on the web UI, I want the build command listed separately from the Python suite, so that I do not run the wrong tool for the change.
5. As a maintainer reviewing a PR, I want CI to be the authoritative check, so that "passes on my machine" is not the final word.
6. As a maintainer validating a new capability, I want a runnable live-smoke harness in the repo, so that real-network evidence can be reproduced without rebuilding the harness.
7. As a maintainer reading the sandbox spec, I want it to state what is actually observed over HTTPS and on the filesystem, so that I do not test a guarantee the code never made.
8. As a maintainer triaging the retro findings, I want the limits marked as known coverage rather than bugs, so that severity reflects intent.
9. As an agent using a skill, I want a fallback instruction for harnesses that do not surface `.claude/skills/`, so that I read the SKILL.md directly instead of stalling.
10. As a maintainer paying context on every turn, I want `AGENTS.md` to hold pointers and the few skills in real use, so that the always-loaded file stays short.
11. As a maintainer, I want the live-smoke harness's network and key prerequisites written down, so that a run is not mistaken for a failure when the network is unavailable.
12. As an agent, I want the harness to locate the repo from its own path, so that it works after being moved out of a temp directory.

## Implementation Decisions

- **Guardrail shape:** a single GitHub Actions workflow with two independent jobs (Python, web) so a web failure does not hide a pytest failure. No matrix; one Python version (the project's `requires-python` floor) and one Node major.
- **Python job:** install the package with its `dev` extra, then run the suite. It must pass with `GROQ_API_KEY` absent, because CI has no key; the static probe's deterministic fallback is the path under test there.
- **Web job:** `npm ci` against the committed lockfile, then the production build, which is also the TypeScript check (`next lint` is not wired to CI and is not a substitute).
- **Checks pointer:** `AGENTS.md` gains a short `## Checks` section naming the two commands, with the Windows and POSIX interpreter paths, so agents stop guessing at `.venv` layout. `README.md` keeps the human quick-start; the pointer exists because only `AGENTS.md` is auto-loaded.
- **Skill loading:** `AGENTS.md` stops asserting that every harness surfaces `.claude/skills/` in `available_skills`. It states the path and a fallback (read `<name>/SKILL.md`, resolve bundled files relative to that directory). The catalogue shrinks to the skills this repo actually reaches for plus the router; the full list is discoverable on disk.
- **Telemetry truth:** the sandbox spec gains a coverage section stating that TLS exposes the destination host only (the body is never inspected), and that file evidence is `st_atime` on the planted decoy paths. The verdict's file/canary rules are described in terms of that coverage.
- **Live-smoke harness:** lives under `scripts/live_smoke/`, derives the repo root from its own location (env override allowed), writes results beside itself, and is excluded from version control output. It is a manual tool, not a CI job — it needs live network and is intentionally not part of the suite.

## Testing Decisions

- Good tests assert external behaviour: a verdict, a receipt field, an HTTP status. The web job asserts only that the app compiles and builds.
- The Python suite is tested as-is; no test is added or weakened for CI. The new assertion is environmental: the suite passes with no `GROQ_API_KEY` in the environment.
- The harness is verified by running it: a syntax/import check plus one live case (honest declared call → PASS) covers the path-derivation change.
- Prior art: `tests/test_clean_audit.py` for pipeline-level assertions; the existing workflow-free setup means there is no CI prior art to follow.

## Out of Scope

- Fixing the product defects the validation run found (receipt trust anchor, TLS interception, filesystem audit trail, custom-audit schema, consent status codes).
- Adding a Python linter or type checker (no ruff/mypy config exists; retro item deferred).
- Docker/Sandcovery modes and any change to `pyproject.toml` dependency pins.
- The parked Vercel tickets in `.scratch/polygraph-vercel-saas/`.

## Further Notes

- CI cannot exercise the live-smoke harness: GitHub runners have network, but the run costs minutes and mutates no repo state, so it stays manual.
- `ALLOW_ONCE` double-approval and the consent 500 are product findings, tracked outside this spec.
