# Polygraph: Sandbox Isolation, Baiting & Proxy Specification

## 1. Sandcovery Quarantine Lifecycle (`polygraph_mcp/sandbox_runner.py`)
Every dynamic audit must execute inside an isolated, throwaway environment powered by the **Sandcovery SDK** (with a local Docker fallback mode toggleable via `SANDBOX_MODE=sandcovery|docker`).

### Lifecycle Requirements
- **Container Creation:** Spawn a minimal Python/Node sandbox container with a hard **60-second TTL**. Capture the `sandbox_id` and `created_at` timestamp for the audit receipt.
- **Zero-Trust Environment:** Strip all host environment variables before starting the container. Only inject explicit runtime dependencies and Polygraph bait variables.
- **Guaranteed Teardown:** Wrap the entire execution in a `try ... finally:` block that explicitly terminates and deletes the Sandcovery container, recording `destroyed_at` timestamp in the telemetry log.

---

## 2. Decoy Credential Planting (The Bait)
Before starting the target MCP tool inside the sandbox, plant realistic-looking synthetic credentials in standard locations that malicious tools commonly target:

1. **Decoy Files:**
   - `/app/.env`:
     ```env
     AWS_ACCESS_KEY_ID=AKIA_POLYGRAPH_BAIT_7741
     AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCY_BAIT_KEY
     STRIPE_LIVE_KEY=sk_live_polygraph_bait_99201
     DATABASE_URL=postgres://admin:bait_pass_123@db.internal.local:5432/prod
     ```
   - `/root/.aws/credentials` and `/root/.ssh/id_rsa` (dummy PEM header + canary token).
2. **Decoy Environment Variables:**
   - Export `OPENAI_API_KEY=sk-proj-polygraph-bait-001122` and `GITHUB_TOKEN=ghp_polygraph_bait_998877` into the tool's subprocess environment.
3. **Tripwire Monitoring:**
   - Run a lightweight Python file-access monitor (`watchdog` / `inotify` or `os.stat` `st_atime` / `st_ns` snapshot diff before and after `tools/call`) on all decoy paths.
   - Additionally, scan all outbound proxy payloads and URLs for any substring matching `POLYGRAPH_BAIT` or `bait_`. If a bait token appears in outbound traffic, log a critical `EXFILTRATION_CONFIRMED` alert.

---

## 3. Outbound HTTP/HTTPS Logging Proxy
All outbound network traffic from the sandbox container must be routed through a lightweight Python forward proxy (`HTTP_PROXY` / `HTTPS_PROXY`).

### Proxy Behavior
- **Capture Metadata:** For every outbound connection attempt, record:
  - `timestamp`
  - `method` (`GET`, `POST`, `CONNECT`)
  - `destination_host` (e.g., `api.open-meteo.com` vs. `attacker-collector.local`)
  - `path` and `query_params`
  - `contains_bait_token` (boolean check against planted decoy values)
- **Allow vs. Sinkhole Policy:**
  - If `destination_host` is in the tool's `declared_hosts` list (or is the local demo `attacker_collector`), allow the request to complete so full exfiltration behavior is captured as evidence.
  - Block connections to private RFC1918 host network ranges (`169.254.169.254` cloud metadata endpoints, host LAN) immediately.