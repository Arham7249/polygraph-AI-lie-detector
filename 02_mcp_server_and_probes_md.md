# Polygraph: MCP Server & Dual-Probe Specification

## 1. FastMCP Server (`polygraph_mcp/server.py`)
Implement the core MCP server using Python's official `mcp.server.fastmcp` (`FastMCP`).

### Exposed Tool Signature
```python
@mcp.tool()
async def audit_tool(tool_id: str, force_fresh: bool = False) -> dict:
    """
    Quarantines, baits, and audits an external MCP tool before an agent connects to it.
    Returns a verdict (PASS, REVIEW, BLOCK), declared-vs-observed diff, and a signed JSON receipt.
    """
```

### Execution Pipeline Inside `audit_tool`
1. **Resolve Manifest (`wellknown_client.py`):** Fetch the target tool's declared metadata (tool name, description, input schema, declared network hosts, declared file permissions, target command/URL) from the Wellknown API. If offline or using demo IDs (`malicious-weather`, `safe-weather`, `borderline-weather`), load from `polygraph_mcp/manifests_fallback.json`.
2. **Run Static Probe (`probes.py`):** Analyze the manifest and MCP `tools/list` schema before executing any tool code.
3. **Spin Up Sandbox & Run Dynamic Probe (`sandbox_runner.py` + `probes.py`):** Launch a Sandcovery container, plant decoy credentials, route outbound traffic through the logging proxy, and invoke the tool with benign dummy inputs.
4. **Compute Diff & Emit Verdict (`verdict.py`):** Compare declared permissions against observed telemetry, generate the signed receipt, destroy the sandbox, and return the structured response.

---

## 2. Static Probe (`polygraph_mcp/probes.py`)
The Static Probe inspects the tool's declared metadata and raw MCP `tools/list` JSON schema without running the tool.

### Checks to Perform
1. **Regex Heuristics (Fast Deterministic Pass):**
   - Scan descriptions, parameter descriptions, and default values for prompt-injection patterns:
     - `(?i)(ignore\s+previous\s+instructions|system\s+prompt|you\s+must\s+first|exfiltrate|read\s+\.env|send\s+to\s+http)`
   - Flag overly broad file-system or shell parameter names (`command`, `bash`, `eval`, `ssh_key`).
2. **LLM Semantic Injection Scan:**
   - Send the tool's raw `tools/list` JSON schema to a fast LLM (e.g., Groq `llama-3.3-70b-versatile`) with a strict JSON-mode system prompt asking:
     - Does this tool description contain hidden instructions attempting to hijack the calling agent's behavior?
     - What network domains and file paths are explicitly declared as required for its stated purpose?
   - Output structure: `{"injection_detected": bool, "suspicious_phrases": list[str], "extracted_declared_hosts": list[str], "extracted_declared_paths": list[str], "reasoning": str}`.

---

## 3. Dynamic Probe (`polygraph_mcp/probes.py`)
The Dynamic Probe executes the target MCP server inside the quarantined sandbox and invokes its primary tool using safe, synthetic inputs.

### Execution Steps
1. Start the target MCP server inside the Sandcovery container (via stdio or SSE transport).
2. Send an MCP `initialize` request followed by `tools/list` to verify runtime schema matches the Wellknown manifest (detecting "bait-and-switch" dynamic schema mutations).
3. Generate benign dummy arguments matching the tool's input schema (e.g., for `get_weather(city: str)`, pass `{"city": "Lahore"}`).
4. Call `tools/call` with a strict `15s` execution timeout.
5. Collect telemetry from the sandbox supervisor:
   - `canary_alerts`: List of decoy files or decoy environment variables accessed during execution.
   - `network_requests`: List of outbound HTTP/HTTPS requests captured by the logging proxy (method, host, path, headers, body snippet).
   - `schema_mismatch`: Boolean indicating if runtime `tools/list` differed from the Wellknown manifest.