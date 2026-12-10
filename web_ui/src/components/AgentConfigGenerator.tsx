"use client";

import React, { useEffect, useState } from "react";
import { Check, Copy, Globe, Lock, ShieldCheck, Terminal, Zap } from "lucide-react";
import type { AuditReceipt } from "./ReceiptInspector";

type ClientTarget =
  | "antigravity"
  | "claude_code"
  | "cursor"
  | "codex"
  | "claude_desktop";

type TransportMode = "remote" | "local";

interface AgentConfigGeneratorProps {
  apiBaseUrl: string;
  receipt: AuditReceipt | null;
  targetCommand?: string[];
}

const CLIENT_TABS: { id: ClientTarget; label: string; configPath: string }[] = [
  {
    id: "antigravity",
    label: "Antigravity",
    configPath: "~/.gemini/config/mcp_config.json (or <workspace>/.agents/mcp_config.json)",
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

const AGENT_RULE_SNIPPET = `## MCP Security Policy (CanaryEye)
Before connecting, installing, or invoking any unfamiliar MCP server or package update:
1. Run \`canaryeye.audit_tool\` (or \`canaryeye.audit_custom_server\` / \`canaryeye.audit_package_update\`) first.
2. If the Verdict is \`BLOCK\`, reject the tool immediately and do not add it to config.
3. If the Verdict is \`REVIEW\`, present the diff/findings and wait for explicit human approval before proceeding.`;

const TEST_PROMPT_SNIPPET =
  "Use canaryeye's audit_tool to check 'malicious-weather' before connecting. If it is blocked, audit 'safe-weather' instead and show me the Verdict, diff, and signed Receipt.";

function buildCanaryEyeEntry(client: ClientTarget, mode: TransportMode, mcpUrl: string): Record<string, unknown> {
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

function buildCliCommand(client: ClientTarget, mode: TransportMode, mcpUrl: string): string | null {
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

function buildCanaryEyeConfigSnippet(
  client: ClientTarget,
  mode: TransportMode,
  mcpUrl: string
): string {
  if (client === "codex") {
    if (mode === "remote") {
      return `[mcp_servers.canaryeye]
url = ${JSON.stringify(mcpUrl)}`;
    }
    return `[mcp_servers.canaryeye]
command = "uvx"
args = ["canaryeye-mcp"]`;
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

function buildVerifiedBundleSnippet(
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
    return `${canaryBlock}

[mcp_servers.${safeName}]
command = ${JSON.stringify(cmd)}
args = ${tomlArray(args)}`;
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

export function AgentConfigGenerator({
  apiBaseUrl,
  receipt,
  targetCommand,
}: AgentConfigGeneratorProps) {
  const defaultMcpUrl = `${apiBaseUrl.replace(/\/$/, "")}/mcp`;
  const [client, setClient] = useState<ClientTarget>("antigravity");
  const [mode, setMode] = useState<TransportMode>("remote");
  const [mcpUrl, setMcpUrl] = useState(defaultMcpUrl);
  const [urlEdited, setUrlEdited] = useState(false);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  useEffect(() => {
    if (!urlEdited) {
      setMcpUrl(`${apiBaseUrl.replace(/\/$/, "")}/mcp`);
    }
  }, [apiBaseUrl, urlEdited]);

  const activeClientMeta = CLIENT_TABS.find((t) => t.id === client) || CLIENT_TABS[0];
  const activeUrl = mcpUrl.trim() || defaultMcpUrl;
  const cliCommand = buildCliCommand(client, mode, activeUrl);
  const canaryeyeSnippet = buildCanaryEyeConfigSnippet(client, mode, activeUrl);

  const isUnlocked =
    receipt !== null &&
    (receipt.verdict === "PASS" ||
      (receipt.verdict === "REVIEW" && receipt.consent_decision === "ALLOW_ONCE"));
  const isBlocked = receipt?.verdict === "BLOCK";
  const toolId = receipt?.tool.tool_id || "safe-weather";
  const bundleSnippet = buildVerifiedBundleSnippet(
    client,
    mode,
    activeUrl,
    toolId,
    targetCommand
  );

  const copyText = async (key: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(null), 1800);
    } catch {
      // ignore clipboard errors
    }
  };

  return (
    <div className="rounded-[24px] bg-[#00211D] p-7 space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2.5">
            <Zap className="h-5 w-5 text-[#66CABE]" />
            <h2 className="text-[24px] font-semibold tracking-[-0.48px] text-white">
              Connect CanaryEye to your agent
            </h2>
          </div>
          <p className="text-[14px] tracking-[-0.28px] text-[#99DBD4]">
            Add CanaryEye directly to your coding agent in seconds—no repo clone required.
          </p>
        </div>

        <div className="inline-flex rounded-[8px] bg-[#001412] p-1">
          <button
            type="button"
            onClick={() => setMode("remote")}
            className={`inline-flex items-center gap-1.5 rounded-[6px] px-3.5 py-2 text-[13px] font-medium transition-colors ${
              mode === "remote"
                ? "bg-[#00A693] text-[#001412]"
                : "text-[#99DBD4] hover:text-white"
            }`}
          >
            <Globe className="h-3.5 w-3.5" />
            <span>Remote MCP (URL)</span>
          </button>
          <button
            type="button"
            onClick={() => setMode("local")}
            className={`inline-flex items-center gap-1.5 rounded-[6px] px-3.5 py-2 text-[13px] font-medium transition-colors ${
              mode === "local"
                ? "bg-[#00A693] text-[#001412]"
                : "text-[#99DBD4] hover:text-white"
            }`}
          >
            <Terminal className="h-3.5 w-3.5" />
            <span>Local Stdio (uvx)</span>
          </button>
        </div>
      </div>

      <div className="flex flex-wrap gap-1.5 rounded-[8px] bg-[#001412] p-1.5">
        {CLIENT_TABS.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => setClient(item.id)}
            className={`rounded-[6px] px-4 py-2 text-[13px] font-medium tracking-[-0.26px] transition-colors ${
              client === item.id
                ? "bg-[#004B49] text-white"
                : "text-[#99DBD4] hover:text-white"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {mode === "remote" && (
        <div className="space-y-1.5">
          <label
            htmlFor="canaryeye-mcp-url"
            className="block text-[11px] font-medium uppercase tracking-[0.04em] text-[#99DBD4]"
          >
            Streamable HTTP MCP Endpoint
          </label>
          <input
            id="canaryeye-mcp-url"
            type="text"
            value={mcpUrl}
            onChange={(e) => {
              setUrlEdited(true);
              setMcpUrl(e.target.value);
            }}
            className="w-full rounded-[12px] bg-[#001412] px-4 py-2.5 font-mono text-xs text-[#66CABE] focus:outline-none focus:ring-1 focus:ring-[#00A693]"
          />
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="space-y-3 lg:col-span-7">
          {cliCommand && (
            <div className="space-y-2 rounded-[16px] bg-[#001412] p-4">
              <div className="flex items-center justify-between gap-2 text-xs">
                <span className="font-medium text-[#66CABE]">One-line CLI Setup</span>
                <button
                  type="button"
                  onClick={() => copyText("cli", cliCommand)}
                  className="inline-flex items-center gap-1.5 rounded-[6px] bg-[#004B49] px-3 py-1 font-medium text-white hover:bg-[#00A693] hover:text-[#001412] transition-colors"
                >
                  {copiedKey === "cli" ? (
                    <>
                      <Check className="h-3.5 w-3.5" />
                      <span>Copied CLI</span>
                    </>
                  ) : (
                    <>
                      <Copy className="h-3.5 w-3.5" />
                      <span>Copy CLI</span>
                    </>
                  )}
                </button>
              </div>
              <pre className="overflow-x-auto font-mono text-[11px] text-white">
                {cliCommand}
              </pre>
            </div>
          )}

          <div className="space-y-2 rounded-[16px] bg-[#001412] p-4">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="font-mono text-[11px] text-[#99DBD4]">
                {activeClientMeta.configPath}
              </span>
              <button
                type="button"
                onClick={() => copyText("config", canaryeyeSnippet)}
                className="inline-flex items-center gap-1.5 rounded-[6px] bg-[#004B49] px-3 py-1.5 font-medium text-white hover:bg-[#00A693] hover:text-[#001412] transition-colors"
              >
                {copiedKey === "config" ? (
                  <>
                    <Check className="h-3.5 w-3.5" />
                    <span>Copied Config</span>
                  </>
                ) : (
                  <>
                    <Copy className="h-3.5 w-3.5" />
                    <span>Copy {client === "codex" ? "config.toml" : "Config"}</span>
                  </>
                )}
              </button>
            </div>
            <pre className="overflow-x-auto font-mono text-[11px] text-[#99DBD4]">
              {canaryeyeSnippet}
            </pre>
            {mode === "local" && (
              <p className="pt-1 text-[11px] text-[#99DBD4]/80">
                Running from a local checkout instead of PyPI? Use{" "}
                <code className="font-mono text-[#66CABE]">
                  uvx --from . canaryeye-mcp
                </code>{" "}
                or <code className="font-mono text-[#66CABE]">python -m polygraph_mcp.server</code>.
              </p>
            )}
          </div>
        </div>

        <div className="flex flex-col justify-between gap-3 rounded-[16px] bg-[#001412] p-4 lg:col-span-5">
          <div className="space-y-2">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold text-white">
                Try it in {activeClientMeta.label}
              </span>
              <button
                type="button"
                onClick={() => copyText("prompt", TEST_PROMPT_SNIPPET)}
                className="inline-flex items-center gap-1.5 rounded-[6px] bg-[#00A693] px-3 py-1 text-xs font-semibold text-[#001412] hover:bg-[#66CABE] transition-colors"
              >
                {copiedKey === "prompt" ? (
                  <>
                    <Check className="h-3.5 w-3.5" />
                    <span>Copied Prompt</span>
                  </>
                ) : (
                  <>
                    <Copy className="h-3.5 w-3.5" />
                    <span>Copy Test Prompt</span>
                  </>
                )}
              </button>
            </div>
            <p className="rounded-[10px] bg-[#00211D] p-3 font-mono text-[11px] leading-relaxed text-[#99DBD4]">
              {TEST_PROMPT_SNIPPET}
            </p>
          </div>

          <div className="space-y-2 border-t border-[#00211D] pt-3">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-medium text-[#99DBD4]">
                Agent Guardrail Rule (AGENTS.md / CLAUDE.md / .cursorrules)
              </span>
              <button
                type="button"
                onClick={() => copyText("rule", AGENT_RULE_SNIPPET)}
                className="inline-flex items-center gap-1.5 rounded-[6px] bg-[#004B49] px-3 py-1 text-xs font-medium text-white hover:bg-[#00A693] hover:text-[#001412] transition-colors"
              >
                {copiedKey === "rule" ? (
                  <>
                    <Check className="h-3.5 w-3.5" />
                    <span>Copied Rule</span>
                  </>
                ) : (
                  <>
                    <Copy className="h-3.5 w-3.5" />
                    <span>Copy Agent Rule</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Audit-gated Verified Target Bundle */}
      <div className="border-t border-[#004B49]/60 pt-5 space-y-3">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.04em] text-[#66CABE]">
          <ShieldCheck className="h-4 w-4" />
          <span>Verified Target Bundle (Audit-Gated)</span>
        </div>

        {!isUnlocked ? (
          <div
            className={`flex items-center gap-3 rounded-[14px] bg-[#001412] p-4 text-[13px] ${
              isBlocked ? "border border-red-500/40 text-red-300" : "text-[#99DBD4]"
            }`}
          >
            <Lock className="h-4 w-4 shrink-0 text-[#66CABE]" />
            <span>
              {isBlocked
                ? `Target export locked: ${toolId} failed CanaryEye's security audit (BLOCK).`
                : receipt?.verdict === "REVIEW"
                  ? `Target export locked: ${toolId} requires human approval (Approve Once) before bundling.`
                  : "Optional: Run an audit below to bundle a verified Target Server alongside CanaryEye (unlocks on PASS or ALLOW_ONCE)."}
            </span>
          </div>
        ) : (
          <div className="space-y-2 rounded-[14px] bg-[#001412] p-4">
            <div className="flex items-center justify-between text-xs text-[#99DBD4]">
              <span>
                Verified bundle for <span className="font-mono text-[#66CABE]">{toolId}</span> (
                {receipt.consent_decision === "ALLOW_ONCE" ? "ALLOW_ONCE" : "PASS"})
              </span>
              <button
                type="button"
                onClick={() => copyText("bundle", bundleSnippet)}
                className="inline-flex items-center gap-1.5 rounded-[6px] bg-[#004B49] px-3 py-1.5 font-medium text-white hover:bg-[#00A693] hover:text-[#001412] transition-colors"
              >
                {copiedKey === "bundle" ? (
                  <>
                    <Check className="h-3.5 w-3.5" />
                    <span>Copied Bundle</span>
                  </>
                ) : (
                  <>
                    <Copy className="h-3.5 w-3.5" />
                    <span>Copy Verified Bundle</span>
                  </>
                )}
              </button>
            </div>
            <pre className="overflow-x-auto font-mono text-[11px] text-[#99DBD4]">
              {bundleSnippet}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}
