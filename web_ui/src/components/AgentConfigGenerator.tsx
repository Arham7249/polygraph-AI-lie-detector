"use client";

import React, { useState } from "react";
import { Check, Copy, Lock, Zap } from "lucide-react";
import type { AuditReceipt } from "./ReceiptInspector";

type ClientTarget = "antigravity" | "claude" | "cursor";

interface AgentConfigGeneratorProps {
  receipt: AuditReceipt | null;
}

function buildConfigSnippet(client: ClientTarget, toolId: string): string {
  const polygraphServer = {
    command: "python",
    args: ["-m", "polygraph_mcp.server"],
    cwd: "<PATH_TO_POLYGRAPH_REPO>",
  };

  if (client === "antigravity") {
    return JSON.stringify(
      {
        mcpServers: {
          polygraph: polygraphServer,
        },
        recommendedAuditCall: {
          tool: "audit_tool",
          arguments: { tool_id: toolId, force_fresh: false },
        },
      },
      null,
      2
    );
  }

  return JSON.stringify(
    {
      mcpServers: {
        polygraph: polygraphServer,
      },
    },
    null,
    2
  );
}

export function AgentConfigGenerator({ receipt }: AgentConfigGeneratorProps) {
  const [client, setClient] = useState<ClientTarget>("antigravity");
  const [copied, setCopied] = useState(false);

  const isUnlocked =
    receipt !== null &&
    (receipt.verdict === "PASS" ||
      (receipt.verdict === "REVIEW" && receipt.consent_decision === "ALLOW_ONCE"));

  const isBlocked = receipt?.verdict === "BLOCK";
  const toolId = receipt?.tool.tool_id || "safe-weather";
  const snippet = buildConfigSnippet(client, toolId);

  const handleCopy = async () => {
    if (!isUnlocked) return;
    try {
      await navigator.clipboard.writeText(snippet);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // ignore clipboard errors
    }
  };

  return (
    <div className="rounded-[24px] bg-[#00211D] p-7 space-y-5">
      <div className="flex items-center gap-3">
        <Zap className="h-5 w-5 text-[#66CABE]" />
        <h3 className="text-[22px] font-semibold tracking-[-0.44px] text-white">
          Connect to your agent
        </h3>
      </div>

      <div className="inline-flex rounded-[6px] bg-[#001412] p-1">
        {(
          [
            { id: "antigravity", label: "Antigravity" },
            { id: "claude", label: "Claude Desktop" },
            { id: "cursor", label: "Cursor" },
          ] as const
        ).map((item) => (
          <button
            key={item.id}
            onClick={() => setClient(item.id)}
            className={`rounded-[4px] px-4 py-2 text-[14px] font-medium tracking-[-0.28px] transition-colors ${
              client === item.id
                ? "bg-[#004B49] text-white"
                : "text-[#99DBD4] hover:text-white"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {!isUnlocked ? (
        <div
          className={`flex items-center gap-3 rounded-[16px] bg-[#001412] p-4 text-[14px] tracking-[-0.28px] ${
            isBlocked ? "border border-red-500/40 text-red-300" : "text-[#99DBD4]"
          }`}
        >
          <Lock className="h-5 w-5 shrink-0 text-[#66CABE]" />
          <span>
            {isBlocked
              ? `Connection locked: ${toolId} failed Polygraph's security audit (BLOCK).`
              : receipt?.verdict === "REVIEW"
                ? `Connection locked: ${toolId} requires one-time human approval (Approve Once) before connecting.`
                : "Run an audit first. Agent connection config unlocks only on PASS or ALLOW_ONCE."}
          </span>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="flex items-center justify-between text-xs text-[#99DBD4]">
            <span>
              Verified for <span className="font-mono text-[#66CABE]">{toolId}</span> (
              {receipt.consent_decision === "ALLOW_ONCE" ? "ALLOW_ONCE" : "PASS"})
            </span>
            <button
              onClick={handleCopy}
              className="inline-flex items-center gap-1.5 rounded-[6px] bg-[#004B49] px-3 py-1.5 font-medium text-white hover:bg-[#00A693] hover:text-[#001412] transition-colors"
            >
              {copied ? (
                <>
                  <Check className="h-3.5 w-3.5" />
                  <span>Copied</span>
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" />
                  <span>Copy mcp_config.json</span>
                </>
              )}
            </button>
          </div>
          <pre className="overflow-x-auto rounded-[16px] bg-[#001412] p-4 font-mono text-[11px] text-[#99DBD4]">
            {snippet}
          </pre>
        </div>
      )}
    </div>
  );
}
