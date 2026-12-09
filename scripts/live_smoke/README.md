# Live smoke test

Real-data validation for the audit pipeline. The target servers here are genuine
MCP stdio servers, and the matrix decides what each one *declares*, so the same
code can be honest or dishonest.

```bash
.venv/Scripts/python.exe scripts/live_smoke/run_matrix.py   # Windows
.venv/bin/python scripts/live_smoke/run_matrix.py           # POSIX
```

Results land in `scripts/live_smoke/results.json` (not committed).

## Prerequisites

- **Live network.** Cases call `api.open-meteo.com`, `api.github.com` and
  `httpbin.org`. Blocked egress turns the network cases into refusals, not
  failures of Polygraph.
- **`GROQ_API_KEY` optional.** Without it the static probe uses its
  deterministic fallback; `REVIEW` verdicts from the LLM scan will not appear.
- The audit runs in the local subprocess sandbox (`SANDBOX_MODE` unset).

## Reading the output

Each case prints the receipt's diff fields plus the tamper matrix:

| Field | Meaning |
|---|---|
| `verdict` | PASS / REVIEW / BLOCK as emitted |
| `observed` | hosts the sandboxed server actually contacted |
| `files` | decoy paths read (decoy paths only — see the sandbox spec, §4) |
| `canary` | bait token seen in plaintext outbound traffic |
| `sig_valid` | Ed25519 check against the pinned key, not the receipt's own |
| `tamper` | `control=True` and an empty `falsely_valid` list means every mutation was rejected |

## Expected shape of a healthy run

- `rt-openmeteo-honest` → **PASS** with real JSON in the tool output.
- `rt-openmeteo-undeclared`, `rt-github-undeclared` → **BLOCK** on the real host.
- `rt-exfil-http` → **BLOCK** with `canary=True`.
- `rt-exfil-https` → **BLOCK** via file evidence, `canary=False` (TLS body is opaque).
- `rt-canary-read` → **BLOCK** with files listed.
- `rt-osfile-undetected` → **PASS** today; the read is outside decoy coverage.
- `forged_with_attacker_key` → `False`; a re-signed receipt is rejected because
  verification is pinned to the signer's configured key.

`rt-osfile-undetected` is a known gap, not a harness bug. If it starts returning
**BLOCK**, filesystem coverage has widened. If `forged_with_attacker_key` ever
returns `True`, the trust anchor has regressed.
