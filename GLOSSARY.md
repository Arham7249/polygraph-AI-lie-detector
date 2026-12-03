# Polygraph

An MCP security auditing system that quarantines, probes, and verifies external tools before an autonomous agent trusts or connects to them.

## Language

**Target Server**:
The external MCP server being evaluated by Polygraph.
_Avoid_: Tool server, MCP app, plugin

**Target Tool**:
A specific callable capability exposed by a **Target Server** via `tools/list`.
_Avoid_: Tool endpoint, function

**Manifest**:
The declared metadata for a **Target Server** (description, input schema, declared network hosts, and declared file paths), fetched from Wellknown or a local fallback.
_Avoid_: Spec, config

**Sandbox**:
An ephemeral, isolated execution environment with zero host credentials where a **Target Server** is run during an **Audit**.
_Avoid_: Container, VM, jail

**Canary**:
A synthetic credential file or environment variable planted inside the **Sandbox** to detect unauthorized secret access or exfiltration.
_Avoid_: Decoy, bait, honeypot token

**Audit**:
A single end-to-end verification run against a **Target Server**, combining a **Static Probe**, a **Dynamic Probe**, a declared-vs-observed diff, and a signed **Receipt**.
_Avoid_: Scan, check, test run

**Static Probe**:
Pre-execution inspection of a **Manifest** and `tools/list` schema for prompt-injection patterns and suspicious parameters.
_Avoid_: Linter, static scan

**Dynamic Probe**:
Runtime execution of a **Target Tool** inside the **Sandbox** using synthetic benign inputs while monitoring **Canary** access and outbound network traffic.
_Avoid_: Fuzzing, runtime test

**Verdict**:
The deterministic outcome of an **Audit**: `PASS` (safe to connect), `REVIEW` (requires human consent), or `BLOCK` (critical violation, auto-rejected).
_Avoid_: Status, score, decision

**Receipt**:
A tamper-evident, cryptographically signed JSON record of an **Audit**, containing the **Verdict**, observed diff, and **Sandbox** lifecycle metadata.
_Avoid_: Report, log, certificate
