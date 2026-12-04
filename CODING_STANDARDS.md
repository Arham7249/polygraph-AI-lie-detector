# Coding Standards

Judgement calls for `/code-review` (mechanical linting and typechecking are enforced by `ruff` and `pyright` in CI).

## Module Boundaries & Types

- **Prefer typed Pydantic models over `dict[str, Any]`** at module boundaries (`Receipt`, `SandboxTelemetry`, `Manifest`, `DynamicProbeResult`). Keep raw `dict` serialization at the outermost JSON/MCP/HTTP boundary only.
- **Single Audit Pipeline**: Both FastMCP (`polygraph_mcp/server.py`) and FastAPI (`polygraph_mcp/api.py`) must delegate to `run_audit_pipeline` rather than duplicating probe/sandbox orchestration.
- **Cohesive Modules**: Keep `sandbox_runner.py` focused on sandbox lifecycle and proxy isolation; if another container runtime is added, split proxy logic into its own module.

## Domain Vocabulary

- Use canonical terms from `GLOSSARY.md` (**Target Server**, **Target Tool**, **Manifest**, **Sandbox**, **Canary**, **Audit**, **Static Probe**, **Dynamic Probe**, **Verdict**, **Receipt**) in user-facing text, schemas, and new symbols.
