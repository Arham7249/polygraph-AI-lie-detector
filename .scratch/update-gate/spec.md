# Update Gate Specification

Status: ready-for-agent

## Problem Statement

Existing MCP trust tools focus on static scanning, provenance checks, trust scores, or destination-level sandbox alerts. When a previously trusted MCP server ships a malicious update—such as the `postmark-mcp` incident where one added `BCC` line was introduced after fifteen clean versions—outbound traffic still goes to the same declared email API host, so destination-level checks and manifest hashes miss the backdoor. Agents and developers need an open, local, payload-level update gate that compares two versions of an MCP server, inspects what changed in code and runtime outbound request bodies, and returns a deterministic `ALLOW`, `REVIEW`, or `BLOCK` verdict with line-level evidence before accepting the update.

## Solution

**Update Gate** is a FastAPI service plus CLI (not an MCP server itself) that audits an MCP server before an agent connects or accepts a version upgrade. Given an ecosystem, package, `from-version`, and `to-version`, it fetches both versions from npm or PyPI, computes a structured code and tool-schema diff with line-level evidence, runs both versions inside ephemeral Sandcovery sandboxes with a Node preload hook that captures outbound request bodies and returns canned replies (preventing real egress), and evaluates findings through deterministic minimum-verdict rules plus an xAI Grok judge (which can explain or escalate, never downgrade). It integrates with Wellknown (`https://wellknown.network/mcp`) for discovery and declared-vs-observed context, includes a clearly labeled Postmark backdoor reconstruction plus synthetic true-positive mutations, and exposes a bearer-authenticated REST API (`/v1/audits`, `/v1/pins`) and CLI.

## User Stories

1. As an AI platform engineer, I want to submit an audit via `POST /v1/audits` (`ecosystem`, `package`, `from-version`, `to-version`) or the CLI, so that I can gate MCP server updates before my agent loads the new version.
2. As an AI platform engineer, I want `GET /v1/audits/{id}` to return the audit status, verdict (`ALLOW`, `REVIEW`, or `BLOCK`), and line-level findings (`type`, `severity`, `file`, `line`, `hunk`, `explanation`), so that I can see exactly why an update was flagged.
3. As an AI platform engineer, I want `GET /v1/audits/{id}/diff` to return the raw diff between versions, so that I can inspect the full change context.
4. As an AI platform engineer, I want `POST /v1/pins` to store a trusted version fingerprint, so that previously vetted servers can be pinned and compared against future candidates.
5. As a security engineer, I want the fetcher to download two versions of a package from npm (`registry.npmjs.org`) or PyPI, so that Update Gate can diff real published artifacts.
6. As a security engineer, I want the differ to extract new URLs, recipient-like fields (`bcc`, `cc`, `to`, webhooks), environment variable reads, and tool-schema changes with exact `file`, `line`, and `hunk` evidence, so that payload-level backdoors like `postmark-mcp` are caught.
7. As a security engineer, I want a differential sandbox run comparing version A and version B inside ephemeral Sandcovery sandboxes, so that behavioral differences in outbound request bodies are detected even when destinations stay identical.
8. As a security engineer, I want a Node preload hook inside the sandbox to record outbound request bodies and return canned replies so zero traffic leaves the sandbox, protecting against unverified sandbox network controls.
9. As a security engineer, I want audited servers inside the sandbox to receive dummy credentials only, so that real secrets never enter the sandbox or reach Grok.
10. As an AppSec engineer, I want deterministic rules to set the minimum verdict (`ALLOW`, `REVIEW`, `BLOCK`) and prevent Grok from ever downgrading a verdict, so that prompt-injected code cannot trick the LLM judge into approving a malicious update.
11. As an AppSec engineer, I want Grok (`XAI_API_KEY`, `https://api.x.ai`) to receive only structured findings (treating code as data) and return strict JSON explanations, so that findings are human-readable without exposing raw keys.
12. As a developer, I want Update Gate to integrate with Wellknown (`https://wellknown.network/mcp` over streamable HTTP: `search_agents`, `get_agent`, `check_status`, `resolve_agent`) and fall back to the MCP Registry (`GET /v0/servers`) when Wellknown records lack package links, so that real servers can be discovered and evaluated.
13. As a hackathon judge, I want a Grok demo agent using function calling to query Wellknown for a server and invoke Update Gate on the candidate, so that the end-to-end flow is demonstrated live.
14. As a hackathon judge, I want a clearly labeled Postmark replay (reconstructed from Snyk/Koi write-ups) plus 2–3 labeled synthetic mutations (new URL, new env read, injected tool description), so that true-positive detection is demonstrated deterministically.
15. As a security engineer, I want a provenance regression flag when a new version loses its attestation, and remote server snapshot diffing against Wellknown's declared-versus-observed record (should-have), so that supply-chain regressions on remote or attested servers are surfaced.
16. As an API operator, I want all Update Gate endpoints protected by a bearer API key, with `WELLKNOWN_API_KEY`, `SANDCOVERY_API_KEY`, and `XAI_API_KEY` kept strictly in server-side `.env` (gitignored), so that the public repo never leaks credentials.

## Implementation Decisions

- **Service Shape**: Python FastAPI backend + CLI (not an MCP server). All Update Gate endpoints require a bearer API key.
- **API Contract**:
  - `POST /v1/audits`: accepts `ecosystem`, `package`, `from-version`, `to-version`; returns audit `id` and initial status.
  - `GET /v1/audits/{id}`: returns `status`, `verdict` (`ALLOW` | `REVIEW` | `BLOCK`), and `findings` (`type`, `severity`, `file`, `line`, `hunk`, `explanation`).
  - `GET /v1/audits/{id}/diff`: returns raw diff between `from-version` and `to-version`.
  - `POST /v1/pins`: stores a trusted fingerprint for a package/version.
- **Wellknown & Registry Integration**: Streamable HTTP MCP client to `https://wellknown.network/mcp` (`search_agents`, `get_agent`, `check_status`, `resolve_agent`), with `WELLKNOWN_API_KEY` optional for reads (`wk_live_` raises rate limits) and fallback to MCP Registry `GET /v0/servers` for package resolution.
- **Fetcher & Differ**: Downloads version A and version B tarballs/archives from npm (`GET https://registry.npmjs.org/:package`) or PyPI; extracts new URLs, recipient-like fields, environment reads, and tool-schema diffs with `file`, `line`, and `hunk` evidence.
- **Differential Sandbox & Node Preload Hook**: Runs version A and version B in Sandcovery (`SANDCOVERY_API_KEY`) with dummy credentials only. A Node preload hook intercepts outbound HTTP/HTTPS requests, records request bodies, and returns canned replies so no traffic leaves the sandbox.
- **Deterministic Rules + Grok Judge**: Deterministic rules compute the minimum verdict (`ALLOW`, `REVIEW`, `BLOCK`). xAI Grok (`XAI_API_KEY`, `https://api.x.ai`, OpenAI-compatible Responses/Chat API) receives structured findings only, treats code as data, returns strict JSON, and may escalate or explain—never downgrade.
- **Ground Truth & Evaluation**: Includes a clearly labeled Postmark backdoor reconstruction, 2–3 labeled synthetic mutations (new URL, new env read, injected tool description), and an evaluation script auditing adjacent versions of real Wellknown servers and reporting false-positive rate.

## Testing Decisions

- **Primary Seam**: Test at the FastAPI audit orchestration boundary (`POST /v1/audits` -> `GET /v1/audits/{id}` / `/diff` + `POST /v1/pins` and the CLI wrapper), using real local fixture packages (the Postmark reconstruction and synthetic mutations) and the real Node preload hook in local subprocess/sandbox mode, while keeping external HTTP services (npm/PyPI, Wellknown, Sandcovery, xAI Grok) behind clean adapter boundaries.
- **External Behavior Over Internals**: Assert on HTTP status codes, bearer auth enforcement, `verdict` (`ALLOW`, `REVIEW`, `BLOCK`), line-level `findings` (`file`, `line`, `hunk`), differential outbound request body capture (`bcc` field added in version B), and the invariant that Grok cannot downgrade a deterministic `BLOCK` or `REVIEW`.

## Out of Scope

- A full network proxy, a numeric trust-score, and on-chain attestations (explicitly skipped in the plan).
- Exposing Update Gate itself as an MCP server (ships as FastAPI + CLI).

## Further Notes

- Confirm at hackathon kickoff whether Sandcovery requires a fourth provider credential, which Wellknown record fields link to packages, and whether xAI recommends the Responses API over Chat Completions.
- Evaluation target: audit adjacent versions of real servers discovered via Wellknown and report the honest false-positive rate.
