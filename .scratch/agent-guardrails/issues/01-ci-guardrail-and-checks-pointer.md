# 01: CI guardrail and Checks pointer

**What to build:** every push and pull request runs the Python suite and the web build, and `AGENTS.md` names both commands so an agent can run them before claiming done.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] `.github/workflows/ci.yml` runs `python -m pytest -q` on a fresh checkout with the `dev` extra installed.
- [x] The same workflow runs `npm ci` and `npm run build` in `web_ui` as a separate job, so a web failure does not mask a Python failure.
- [x] The Python job passes with `GROQ_API_KEY` unset (the deterministic static-probe fallback is what CI exercises).
- [x] `AGENTS.md` has a `## Checks` section naming the Python command (Windows and POSIX interpreter paths) and the web build command, with expected runtime.
- [x] The workflow file is valid YAML and the commands it lists are the ones the repo actually runs.

## Comments

- Verified locally: `env -u GROQ_API_KEY .venv/Scripts/python.exe -m pytest -q` → **27 passed in 64s**.
- `cd web_ui && npm run build` → exit 0 (static pages generated, 4/4).
- `ci.yml` parsed with PyYAML: 2 jobs (`python`, `web`), 4 steps each, `working-directory: web_ui` on the web job.
- Not verified: an actual GitHub Actions run (no remote push in this session), so runner-image behaviour — e.g. `npm ci` against the committed lockfile on Node 20 — is unproven until the first push.
