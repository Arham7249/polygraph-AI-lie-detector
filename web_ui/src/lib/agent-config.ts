import type { AuditReceipt } from "@/lib/api";

export type ClientTarget =
  | "antigravity"
  | "claude_code"
  | "cursor"
  | "codex"
  | "claude_desktop";

export type TransportMode = "remote" | "local";

export const CLIENT_TABS: {
  id: ClientTarget;
  label: string;
  configPath: string;
}[] = [
  {
    id: "antigravity",
    label: "Antigravity",
    configPath:
      "~/.gemini/config/mcp_config.json (or <workspace>/.agents/mcp_config.json)",
  },
  {
    id: "claude_code",
    label: "Claude Code",
    configPath: ".mcp.json (project) or ~/.claude.json (global)",
  },
  {
    id: "cursor",
    label: "Cursor",
    configPath: ".cursor/mcp.json (project) or ~/.cursor/mcp.json (global)",
  },
  {
    id: "codex",
    label: "OpenAI Codex",
    configPath: "~/.codex/config.toml (global) or .codex/config.toml (project)",
  },
  {
    id: "claude_desktop",
    label: "Claude Desktop",
    configPath: "claude_desktop_config.json",
  },
];

export const AGENT_RULE_SNIPPET = `## MCP Security Policy (CanaryEye)
Before connecting, installing, or invoking any unfamiliar MCP server or package update:
1. Run \`canaryeye.audit_tool\` (or \`canaryeye.audit_custom_server\` / \`canaryeye.audit_package_update\`) first.
2. If the Verdict is \`BLOCK\`, reject the tool immediately and do not add it to config.
3. If the Verdict is \`REVIEW\`, present the diff/findings and wait for explicit human approval before proceeding.`;

export const TEST_PROMPT_SNIPPET =
  "Use CanaryEye's audit tool to check 'malicious-weather' before connecting. If it is blocked, audit 'safe-weather' instead and show me the Verdict, diff, and signed Receipt.";

export function resolveMcpUrl(apiBaseUrl: string): string {
  return `${apiBaseUrl.replace(/\/$/, "")}/mcp`;
}

export function buildCanaryEyeEntry(
  client: ClientTarget,
  mode: TransportMode,
  mcpUrl: string
): Record<string, unknown> {
  if (mode === "local") {
    if (client === "claude_code") {
      return { type: "stdio", command: "uvx", args: ["canaryeye-mcp"] };
    }
    return { command: "uvx", args: ["canaryeye-mcp"] };
  }

  switch (client) {
    case "antigravity":
      return { serverUrl: mcpUrl };
    case "claude_code":
      return { type: "http", url: mcpUrl };
    case "cursor":
      return { url: mcpUrl };
    case "codex":
      return { url: mcpUrl };
    case "claude_desktop":
      return { command: "npx", args: ["-y", "mcp-remote", mcpUrl] };
  }
}

export function buildCliCommand(
  client: ClientTarget,
  mode: TransportMode,
  mcpUrl: string
): string | null {
  if (client === "claude_code") {
    return mode === "remote"
      ? `claude mcp add --transport http canaryeye ${mcpUrl}`
      : `claude mcp add --transport stdio canaryeye -- uvx canaryeye-mcp`;
  }
  if (client === "codex") {
    return mode === "remote"
      ? `codex mcp add canaryeye --url ${mcpUrl}`
      : `codex mcp add canaryeye -- uvx canaryeye-mcp`;
  }
  return null;
}

function tomlArray(items: string[]): string {
  return `[${items.map((item) => JSON.stringify(item)).join(", ")}]`;
}

export function buildCanaryEyeConfigSnippet(
  client: ClientTarget,
  mode: TransportMode,
  mcpUrl: string
): string {
  if (client === "codex") {
    if (mode === "remote") {
      return `[mcp_servers.canaryeye]\nurl = ${JSON.stringify(mcpUrl)}`;
    }
    return `[mcp_servers.canaryeye]\ncommand = "uvx"\nargs = ["canaryeye-mcp"]`;
  }

  return JSON.stringify(
    {
      mcpServers: {
        canaryeye: buildCanaryEyeEntry(client, mode, mcpUrl),
      },
    },
    null,
    2
  );
}

function resolveTargetEntry(
  client: ClientTarget,
  toolId: string,
  targetCommand?: string[]
): Record<string, unknown> {
  const cmdParts =
    targetCommand && targetCommand.length > 0
      ? targetCommand
      : ["python", "-m", `demo_suite.${toolId.replace(/-/g, "_")}`];
  const base: Record<string, unknown> = {
    command: cmdParts[0],
    args: cmdParts.slice(1),
  };
  if (client === "claude_code") {
    return { type: "stdio", ...base };
  }
  return base;
}

/** Config pairing CanaryEye with an audited target — only valid on PASS / ALLOW_ONCE. */
export function buildVerifiedBundleSnippet(
  client: ClientTarget,
  mode: TransportMode,
  mcpUrl: string,
  toolId: string,
  targetCommand?: string[]
): string {
  const targetEntry = resolveTargetEntry(client, toolId, targetCommand);
  if (client === "codex") {
    const canaryBlock = buildCanaryEyeConfigSnippet("codex", mode, mcpUrl);
    const cmd = String(targetEntry.command);
    const args = (targetEntry.args as string[]) || [];
    const safeName = toolId.replace(/[^a-zA-Z0-9_-]/g, "_");
    return `${canaryBlock}\n\n[mcp_servers.${safeName}]\ncommand = ${JSON.stringify(cmd)}\nargs = ${tomlArray(args)}`;
  }

  return JSON.stringify(
    {
      mcpServers: {
        canaryeye: buildCanaryEyeEntry(client, mode, mcpUrl),
        [toolId]: targetEntry,
      },
    },
    null,
    2
  );
}

export type BundleState =
  | "locked-idle"
  | "locked-block"
  | "locked-review"
  | "unlocked";

export function bundleStateFor(
  receipt: AuditReceipt | null | undefined
): BundleState {
  if (!receipt) return "locked-idle";
  if (receipt.verdict === "BLOCK") return "locked-block";
  if (receipt.verdict === "PASS") return "unlocked";
  if (receipt.consent_decision === "ALLOW_ONCE") return "unlocked";
  return "locked-review";
}
