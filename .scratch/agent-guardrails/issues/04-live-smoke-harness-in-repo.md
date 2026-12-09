# 04: Live-smoke harness shipped in the repo

**What to build:** the real-data validation harness lives in the repo and runs from a fresh checkout, so real-network evidence can be reproduced without rebuilding it from scratch.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] `scripts/live_smoke/` contains the target MCP server and the audit matrix that drives live hosts, canary reads and real exfiltration.
- [x] The matrix locates the repo root from its own path (env override accepted) and writes results beside itself instead of into a temp directory.
- [x] Generated results are excluded from version control; the harness itself is committed.
- [x] A short README states the prerequisites (live network, optional `GROQ_API_KEY`) and how to read a PASS/BLOCK result.
- [x] The harness runs end to end against the live network, and one honest declared case returns PASS with a valid signature.

## Comments

- Ran `scripts/live_smoke/run_matrix.py` end to end. Verdicts: openmeteo-honest **PASS**, openmeteo-undeclared **BLOCK**, github-undeclared **BLOCK**, exfil-http **BLOCK** (canary true), exfil-https **BLOCK**, osfile-undetected **PASS** (known gap), canary-read **BLOCK**. `wrote scripts/live_smoke/results.json`.
- First run exposed a harness bug: on receipts where a tampered field was already empty/false, the "mutation" left the payload identical and was reported as a falsely-valid receipt. Fixed by skipping no-op mutations while keeping `control_unchanged` always present. After the fix, only `forged_with_attacker_key` is accepted — the real product gap.
- `results.json` is ignored via `scripts/live_smoke/results*.json`; `git status` shows only the harness sources.
- Follow-up: after the receipt trust anchor landed, `forged_with_attacker_key` now reports `False` and the README's expected-shape section says so.
- The `os_file` target is configurable through `POLYGRAPH_OS_FILE` so it is not Windows-only; the default stays `C:\Windows\win.ini`.
