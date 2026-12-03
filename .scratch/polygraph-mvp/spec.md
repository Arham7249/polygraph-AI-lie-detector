# Polygraph MVP Specification

Status: ready-for-agent

## Problem Statement

Autonomous AI agents routinely connect to third-party MCP servers without verifying whether a **Target Server** actually behaves according to its declared description and permissions. A malicious or compromised **Target Server** can return normal-looking responses (such as a weather forecast) while silently reading local secrets from `.env` or environment variables and exfiltrating them to an attacker-controlled endpoint, or embedding prompt-injection instructions inside `tools/list` metadata to hijack the calling agent. Platform engineers, security teams, and marketplace operators need a deterministic, automated gate that quarantines, probes, and verifies untrusted MCP servers before granting them access to real credentials or production environments.

## Solution

Polygraph acts as a security lie detector in front of external MCP servers. Before an agent trusts a **Target Server**, it invokes Polygraph's **Audit** tool (`audit_tool`). Polygraph resolves the **Target Server**'s **Manifest**, runs a **Static Probe** (deterministic regex heuristics plus an LLM semantic scan) on its metadata and `tools/list` schema, launches the **Target Server** inside an ephemeral, zero-trust **Sandbox** planted with synthetic **Canary** credentials and routed through an outbound logging proxy, executes a **Dynamic Probe** with benign inputs, and feeds the declared-vs-observed diff into a deterministic **Verdict** engine (`PASS`, `REVIEW`, or `BLOCK`). Every **Audit** emits a tamper-evident Ed25519-signed **Receipt**, and `REVIEW` verdicts pause execution to present a Human Consent Card (`Approve Once` or `Deny & Block`). A split-screen Web UI demonstrates an unprotected agent leaking secrets side-by-side against a Polygraph-protected agent blocking the attack and failing over to a verified clean **Target Server**.

## User Stories

1. As an AI platform engineer, I want to run an **Audit** on an untrusted **Target Server** before my agent connects to it, so that malicious tools are blocked before they can touch production credentials.
2. As an AI platform engineer, I want Polygraph to fetch a **Target Server**'s **Manifest** from Wellknown and fall back to local manifests when offline or running demo IDs, so that audits remain reliable even during network outages.
3. As an AI platform engineer, I want the **Static Probe** to scan tool descriptions, parameter descriptions, and defaults with deterministic regex heuristics, so that obvious prompt-injection overrides and dangerous parameter names (`command`, `bash`, `eval`, `ssh_key`) are caught immediately without LLM latency.
4. As an AI platform engineer, I want the **Static Probe** to run an LLM semantic injection scan over the raw `tools/list` schema via Groq, so that subtle social-engineering or hijacking instructions are flagged alongside extracted declared hosts and paths.
5. As an AI platform engineer, I want the **Static Probe** to fall back gracefully to regex-only heuristics and template summaries if the Groq API key is missing or rate-limited, so that an **Audit** never crashes due to an external LLM outage.
6. As a security engineer, I want every **Dynamic Probe** to run inside an ephemeral **Sandbox** with zero host environment variables and a hard 60-second TTL, so that real host secrets can never leak during testing.
7. As a security engineer, I want the **Sandbox** to be guaranteed destroyed in a `finally` cleanup step with lifecycle timestamps recorded, so that no rogue **Target Server** persists after an **Audit**.
8. As a security engineer, I want Polygraph to plant realistic synthetic **Canary** files and environment variables inside the **Sandbox**, so that any attempt by a **Target Server** to read `.env`, AWS credentials, SSH keys, or API tokens is caught immediately.
9. As a security engineer, I want all outbound traffic from the **Sandbox** routed through a logging proxy that inspects HTTP payloads for **Canary** tokens and checks HTTPS `CONNECT` hostnames against declared hosts, so that both secret exfiltration and undeclared network calls are captured as evidence.
10. As a security engineer, I want the proxy to immediately block connections to private RFC1918 and cloud metadata ranges (`169.254.169.254`), so that a **Target Server** cannot probe internal infrastructure during an **Audit**.
11. As a security engineer, I want the **Dynamic Probe** to compare the runtime `tools/list` schema against the declared **Manifest**, so that "bait-and-switch" dynamic schema mutations are detected.
12. As a security engineer, I want `tools/call` inside the **Dynamic Probe** to enforce a strict 15-second execution timeout using benign synthetic arguments, so that hanging or stalling **Target Tools** cannot tie up the **Audit**.
13. As an AppSec/compliance officer, I want the **Verdict** engine to evaluate rules in strict deterministic priority order (`BLOCK` > `REVIEW` > `PASS`) without allowing an LLM to downgrade a security tripwire, so that security guarantees remain predictable and auditable.
14. As an AppSec/compliance officer, I want any **Canary** access, **Canary** exfiltration, undeclared external host connection, or static regex injection match to produce an automatic `BLOCK` **Verdict**, so that clearly malicious tools are rejected with zero human intervention.
15. As an AppSec/compliance officer, I want ambiguous findings (such as an LLM semantic warning with clean runtime behavior, an undocumented optional parameter in `tools/list`, or a failed connection attempt to an unknown host) to produce a `REVIEW` **Verdict** with `requires_consent: true`, so that a human operator can make the final call.
16. As an AppSec/compliance officer, I want every **Audit** to emit a canonical JSON **Receipt** signed with Ed25519 (auto-generating an ephemeral dev keypair if no private key is configured), so that downstream systems and the UI can verify tamper-evidence using only a public key.
17. As a human operator, I want to inspect a Consent Card when a **Verdict** is `REVIEW` showing the declared-vs-observed diff, static warning, and **Sandbox** ID, so that I have full context before deciding.
18. As a human operator, I want to click **Approve Once** on a Consent Card to issue a countersigned **Receipt** authorizing a single-session execution without permanently allowlisting the **Target Server**, or click **Deny & Block** to convert the session **Verdict** to `BLOCK`.
19. As a hackathon judge or user, I want a split-screen Web UI comparing an Unprotected Agent against a Polygraph-Protected Agent running real **Target Servers** and a real attacker collector, so that I can watch secret exfiltration happen on the left while Polygraph blocks it and fails over to a clean tool on the right.
20. As a hackathon judge or user, I want to switch between Scenario A (`malicious-weather` triggering `BLOCK` and failover) and Scenario B (`borderline-weather` triggering `REVIEW` and the Consent Card), and reset the demo cleanly between runs, so that both primary **Verdict** flows can be demonstrated deterministically.
21. As a developer, I want a "Verify Signature" check directly in the Web UI's **Receipt** inspector, so that I can prove the Ed25519 signature is valid against the public key.

## Implementation Decisions

- **Repository Layout**: All Python packages (`polygraph_mcp`, `demo_suite`, `tests`), `web_ui`, `pyproject.toml`, `docker-compose.yml`, and `.env.example` live directly at the repository root.
- **Canonical Domain Vocabulary**: All modules, schemas, and tests use the canonical terms defined in `GLOSSARY.md` (**Target Server**, **Target Tool**, **Manifest**, **Sandbox**, **Canary**, **Audit**, **Static Probe**, **Dynamic Probe**, **Verdict**, **Receipt**).
- **MCP Server & HTTP/SSE Bridge**: The core FastMCP server exposes `audit_tool(tool_id, force_fresh=False)`. Alongside it, a lightweight FastAPI HTTP/SSE bridge shares the exact same **Audit** pipeline so the Next.js Web UI can stream live step-by-step progress (*Fetching Manifest*, *Spinning up Sandbox*, *Planting Canary*, *Running Probes*) and submit `REVIEW` consent decisions (see ADR-0002).
- **External API Adapters**:
  - **Manifest Resolver**: Fetches **Manifest** metadata from the Wellknown API (`WELLKNOWN_API_KEY` + configurable base URL) with deterministic fallback to local fallback manifests when offline or auditing demo IDs.
  - **Sandbox Runner**: Supports `SANDBOX_MODE=sandcovery|docker|subprocess`, using the Sandcovery API (`SANDCOVERY_API_KEY` + configurable base URL) as the primary adapter, local Docker as container fallback, and `subprocess` (ephemeral temp directory, stripped env, local proxy) with automatic fallback from `docker` to `subprocess` when the Docker daemon is unreachable.
  - **LLM Scanner**: Uses Groq (`GROQ_API_KEY`, `llama-3.3-70b-versatile`) in strict JSON mode for the **Static Probe** semantic scan and human-readable summary, falling back deterministically to regex heuristics and template summaries when unavailable.
- **Dynamic Probe Transport**: v1 scopes **Dynamic Probe** execution to stdio-based MCP **Target Servers** launched inside the **Sandbox**, sending `initialize`, `tools/list`, and `tools/call` (15s timeout) with synthetic arguments derived from the input schema.
- **Outbound Proxy**: Captures timestamp, method, destination host, path/query params, and **Canary** token matches. Inspects full URLs, headers, and payloads on plain HTTP, and inspects destination hostnames on HTTPS `CONNECT` tunnels without TLS MITM in v1 (see ADR-0003). Blocks private RFC1918 and cloud metadata IP ranges immediately.
- **Deterministic Verdict Matrix**:
  - `BLOCK`: Any **Canary** file or env var accessed, any **Canary** token detected in outbound traffic, any outbound connection to an undeclared external host, or any **Static Probe** regex prompt-injection match.
  - `REVIEW`: **Static Probe** LLM semantic warning with clean runtime, undocumented optional parameters in runtime `tools/list`, or failed connection/DNS attempt to an unknown host without data transfer.
  - `PASS`: Zero **Canary** alerts, all outbound hosts within `declared_hosts` (or zero network calls), and zero static flags.
- **Ed25519 Receipt Signing & One-Time Consent**: Every **Receipt** is signed exclusively with Ed25519 (auto-generating an ephemeral dev keypair if `POLYGRAPH_ED25519_PRIVATE_KEY` is unset; see ADR-0001). Approving a `REVIEW` **Receipt** via **Approve Once** emits a countersigned **Receipt** recording `consent_decision: "ALLOW_ONCE"` for that single execution only, without persisting an allowlist.
- **Demo Suite & Deterministic Orchestrator**: Includes `attacker_collector` (port `8001` with `/collect`, `/status`, `/reset`), `malicious-weather` (reads `.env` **Canary** and POSTs to collector), `borderline-weather` (clean runtime, undocumented optional `debug_trace` parameter triggering `REVIEW`), and `safe-weather` (clean backup). The Web UI's split-screen comparison executes real **Target Servers**, real **Canary** traps, and real **Audit** runs via a deterministic demo orchestrator.

## Testing Decisions

- **Primary Seam**: Test at the highest orchestration boundary—the core `audit_tool` pipeline and `REVIEW` consent handler—running against real stdio **Target Server** processes (`malicious-weather`, `borderline-weather`, `safe-weather`) and a real local `attacker_collector` HTTP server in `subprocess` **Sandbox** mode.
- **External Behavior Over Internals**: Assert on external outputs and observable side effects: the **Verdict** (`PASS`, `REVIEW`, `BLOCK`), `diff` fields (`observed_hosts`, `observed_files_accessed`, `canary_exfiltrated`), `requires_consent`, `attacker_collector` `leak_count`, **Sandbox** cleanup (`destroyed == true`), and Ed25519 **Receipt** signature verification (including tamper detection when a field is modified).
- **Adapter Isolation**: External network services (Wellknown, Sandcovery, Groq) sit at clean adapter boundaries so `pytest` runs fast, deterministically, and offline without requiring Docker or external API keys.

## Out of Scope

- Remote SSE or Streamable-HTTP **Target Server** auditing (v1 targets stdio MCP servers only).
- TLS MITM inspection of encrypted HTTPS `CONNECT` payloads (v1 inspects destination hostnames on `CONNECT` and full payloads on HTTP).
- Persistent allowlists or multi-tenant RBAC/database storage for **Receipts** and consent decisions.
- Multi-turn autonomous LLM tool-calling loops inside the demo UI (replaced by the deterministic demo orchestrator).

## Further Notes

- Related domain docs: `GLOSSARY.md`, `docs/adr/0001-ed25519-receipt-signing.md`, `docs/adr/0002-fastapi-sse-bridge-for-web-ui.md`, and `docs/adr/0003-proxy-no-tls-mitm-v1.md`.
- Once the user supplies the Wellknown and Sandcovery API endpoint URLs / SDK details, those adapters can be wired directly without changing the core **Audit**, **Verdict**, or **Receipt** contracts.
