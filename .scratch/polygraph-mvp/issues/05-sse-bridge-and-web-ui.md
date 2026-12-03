# 05: FastAPI SSE Bridge & Split-Screen Demo Dashboard

**What to build:** Expose the FastAPI HTTP/SSE bridge sharing the core **Audit** pipeline and build the dark-mode Next.js + Tailwind split-screen dashboard comparing an Unprotected Agent (left) against a Polygraph-Protected Agent (right) running real **Target Servers**, real **Canary** traps, and `attacker_collector`.

**Blocked by:** 02: Malicious Exfiltration & BLOCK Path, 03: Static Probe & REVIEW Consent Flow

**Status:** ready-for-agent

- [ ] FastAPI HTTP/SSE bridge streams live **Audit** steps (*Fetching Manifest*, *Spinning up Sandbox*, *Planting Canary*, *Running Probes*), exposes **Receipt** verification, and handles `REVIEW` consent submissions.
- [ ] Top control bar includes pre-filled task prompt, Scenario A (`malicious-weather`) / Scenario B (`borderline-weather`) selector, **Run Side-by-Side Comparison**, and **Reset Demo** (resetting `attacker_collector`).
- [ ] Left panel executes the unprotected **Target Server** directly, streams terminal logs, and displays the live `EXFILTRATED SECRETS` counter and stolen payload from `attacker_collector`.
- [ ] Right panel executes `audit_tool` before connecting, renders the live progress stepper, Declared-vs-Observed Diff Card, **Verdict** badge, signed **Receipt** inspector with working **Verify Signature** check, and automatic failover to `safe-weather` on `BLOCK` (keeping `EXFILTRATED SECRETS: 0`).
- [ ] Scenario B (`REVIEW`) opens the Human Consent Card displaying the diff, static warning, **Sandbox** ID, **Approve Once (Log Consent)**, and **Deny & Block** actions.
