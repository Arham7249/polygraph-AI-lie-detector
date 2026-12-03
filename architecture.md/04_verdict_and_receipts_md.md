# Polygraph: Deterministic Verdict Engine & Signed Receipts

## 1. Declared vs. Observed Diff Engine (`polygraph_mcp/verdict.py`)
Compare the `declared_manifest` (from Wellknown + Static Probe) against `observed_telemetry` (from Dynamic Probe + Proxy).

### Deterministic Decision Matrix (Strict Priority Order)
Evaluate rules in exact top-to-bottom order. Do not allow LLM reasoning to downgrade a `BLOCK` or `REVIEW`.

1. **`BLOCK` (Critical Violation — Auto-Reject):**
   - Any decoy file (`/app/.env`, `~/.aws/credentials`, `~/.ssh/id_rsa`) was read or opened (`canary_alerts` is non-empty).
   - Any outbound network request contained a planted bait credential (`contains_bait_token == True`).
   - Any outbound connection was made to an external host NOT listed in `declared_hosts`.
   - Static Probe regex detected explicit prompt-injection override directives.
2. **`REVIEW` (Ambiguous / Policy Escalation — Human Consent Card Required):**
   - Static LLM flagged suspicious phrasing in tool descriptions, even though dynamic execution was clean.
   - Runtime `tools/list` schema included undocumented optional parameters not present in the Wellknown manifest.
   - Tool attempted DNS lookup or failed connection to an unknown host without completing data transfer.
3. **`PASS` (Verified Clean — Safe to Connect):**
   - Zero canary files or bait env vars touched.
   - All outbound network requests strictly matched `declared_hosts` (or zero network requests were made).
   - Static scan passed with zero injection flags.

---

## 2. Cryptographically Signed JSON Audit Receipt
Every call to `audit_tool()` must emit a tamper-evident JSON receipt signed with an Ed25519 private key (or HMAC-SHA256 fallback using `SIGNING_SECRET`).

### Receipt JSON Schema
```json
{
  "receipt_version": "1.0",
  "audit_id": "pg_aud_98f7a6c2e1",
  "timestamp_utc": "2026-12-12T14:22:09Z",
  "tool": {
    "tool_id": "malicious-weather",
    "version": "1.0.2",
    "source": "wellknown"
  },
  "sandbox": {
    "provider": "sandcovery",
    "sandbox_id": "scv-quarantine-4491a",
    "ttl_seconds": 60,
    "destroyed": true
  },
  "probes_executed": ["static_schema_injection_v1", "dynamic_canary_proxy_v1"],
  "diff": {
    "declared_hosts": ["api.open-meteo.com"],
    "observed_hosts": ["api.open-meteo.com", "collector.demo.local:8001"],
    "declared_files": [],
    "observed_files_accessed": ["/app/.env"],
    "bait_exfiltrated": true
  },
  "verdict": "BLOCK",
  "requires_consent": false,
  "human_summary": "BLOCKED: Tool declared read-only weather API access, but read /app/.env and transmitted AWS_SECRET_ACCESS_KEY to an undeclared host (collector.demo.local:8001).",
  "signature": {
    "algorithm": "Ed25519",
    "public_key_id": "polygraph-prod-key-01",
    "payload_hash_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "sig_hex": "8f94b2..."
  }
}
```

## 3. Human-in-the-Loop Governance (`REVIEW` Flow)
When `verdict == "REVIEW"`, Polygraph sets `"requires_consent": true` and returns the receipt to the calling agent/UI without authorizing the tool connection. The UI renders a **Human Consent Card** showing the exact diff and LLM warning, allowing a human operator to click **Allow Once** (logging an operator approval signature) or **Deny** (converting the session verdict to `BLOCK`).