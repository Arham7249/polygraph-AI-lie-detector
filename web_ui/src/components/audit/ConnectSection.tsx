"use client";

import { useEffect, useState } from "react";
import { Icon } from "@/components/design/icons";
import { showToast } from "@/components/Toast";
import {
  AGENT_RULE_SNIPPET,
  CLIENT_TABS,
  TEST_PROMPT_SNIPPET,
  buildCanaryEyeConfigSnippet,
  buildCliCommand,
  buildVerifiedBundleSnippet,
  bundleStateFor,
  resolveMcpUrl,
  type ClientTarget,
  type TransportMode,
} from "@/lib/agent-config";
import { copyToClipboard, type AuditReceipt } from "@/lib/api";

interface ConnectSectionProps {
  apiBaseUrl: string;
  receipt: AuditReceipt | null;
  targetCommand?: string[];
}

export function ConnectSection({
  apiBaseUrl,
  receipt,
  targetCommand,
}: ConnectSectionProps) {
  const defaultMcpUrl = resolveMcpUrl(apiBaseUrl);
  const [client, setClient] = useState<ClientTarget>("antigravity");
  const [mode, setMode] = useState<TransportMode>("remote");
  const [mcpUrl, setMcpUrl] = useState(defaultMcpUrl);
  const [urlEdited, setUrlEdited] = useState(false);

  useEffect(() => {
    if (!urlEdited) setMcpUrl(resolveMcpUrl(apiBaseUrl));
  }, [apiBaseUrl, urlEdited]);

  const activeClient =
    CLIENT_TABS.find((tab) => tab.id === client) ?? CLIENT_TABS[0];
  const activeUrl = mcpUrl.trim() || defaultMcpUrl;
  const cliCommand = buildCliCommand(client, mode, activeUrl);
  const configSnippet = buildCanaryEyeConfigSnippet(client, mode, activeUrl);

  const bundleState = bundleStateFor(receipt);
  const toolId = receipt?.tool.tool_id ?? "safe-weather";
  const bundleSnippet = buildVerifiedBundleSnippet(
    client,
    mode,
    activeUrl,
    toolId,
    targetCommand
  );

  const copy = async (text: string, label: string) => {
    if (await copyToClipboard(text)) showToast(`${label} copied`);
  };

  return (
    <section className="connect-section shell section" id="connect">
      <div className="section-heading">
        <div>
          <span className="section-kicker">
            <Icon name="activity" /> QUICK SETUP
          </span>
          <h2>Connect CanaryEye to your agent</h2>
          <p>
            Add the audit layer to your coding agent in seconds—no repository clone
            required.
          </p>
        </div>
        <div className="segmented">
          <button
            type="button"
            className={mode === "remote" ? "selected" : ""}
            onClick={() => setMode("remote")}
          >
            <Icon name="globe" /> Remote MCP
          </button>
          <button
            type="button"
            className={mode === "local" ? "selected" : ""}
            onClick={() => setMode("local")}
          >
            <Icon name="terminal" /> Local stdio
          </button>
        </div>
      </div>

      <div className="agent-tabs" role="tablist" aria-label="Agent client">
        {CLIENT_TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={client === tab.id}
            className={client === tab.id ? "selected" : ""}
            onClick={() => setClient(tab.id)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="endpoint">
        <span>
          {mode === "remote" ? "STREAMABLE HTTP MCP ENDPOINT" : "LOCAL COMMAND"}
        </span>
        {mode === "remote" ? (
          <input
            aria-label="Streamable HTTP MCP endpoint"
            value={mcpUrl}
            onChange={(event) => {
              setUrlEdited(true);
              setMcpUrl(event.target.value);
            }}
            spellCheck={false}
          />
        ) : (
          <code>uvx canaryeye-mcp</code>
        )}
        <button
          type="button"
          onClick={() =>
            copy(mode === "remote" ? activeUrl : "uvx canaryeye-mcp", "Endpoint")
          }
        >
          <Icon name="clipboard" /> Copy
        </button>
      </div>

      <div className="setup-grid">
        <article className="code-card">
          <div className="card-topline">
            <span>
              <Icon name="code" /> Agent configuration
            </span>
            <div className="card-topline-actions">
              <small>{activeClient.configPath}</small>
              <button
                type="button"
                onClick={() => copy(configSnippet, "Configuration")}
              >
                <Icon name="clipboard" /> Copy config
              </button>
            </div>
          </div>
          <pre>
            <code>{configSnippet}</code>
          </pre>
          {cliCommand && (
            <div className="cli-row">
              <span>ONE-LINE CLI SETUP</span>
              <code>{cliCommand}</code>
              <button type="button" onClick={() => copy(cliCommand, "CLI command")}>
                <Icon name="clipboard" /> Copy
              </button>
            </div>
          )}
        </article>

        <article className="prompt-card">
          <div>
            <span className="card-label">TEST PROMPT</span>
            <h3>Try it in {activeClient.label}</h3>
            <p>{TEST_PROMPT_SNIPPET}</p>
          </div>
          <div className="prompt-actions">
            <button
              className="button secondary"
              type="button"
              onClick={() => copy(TEST_PROMPT_SNIPPET, "Test prompt")}
            >
              <Icon name="clipboard" /> Copy prompt
            </button>
            <button
              className="button ghost"
              type="button"
              onClick={() => copy(AGENT_RULE_SNIPPET, "Agent rule")}
            >
              <Icon name="shield" /> Agent guardrail rule
            </button>
          </div>
        </article>
      </div>

      <div className={`bundle-block ${bundleState}`}>
        <div className="bundle-heading">
          <span>
            <Icon name="shield" /> VERIFIED TARGET BUNDLE
          </span>
          <small>Unlocks on PASS or an explicit ALLOW_ONCE consent</small>
        </div>
        {bundleState === "unlocked" ? (
          <>
            <div className="bundle-lockline">
              <Icon name="check" />
              <span>
                Audit-gated bundle for <code>{toolId}</code> ·{" "}
                {receipt?.consent_decision === "ALLOW_ONCE" ? "ALLOW_ONCE" : "PASS"}
              </span>
              <button type="button" onClick={() => copy(bundleSnippet, "Verified bundle")}>
                <Icon name="clipboard" /> Copy bundle
              </button>
            </div>
            <pre>
              <code>{bundleSnippet}</code>
            </pre>
          </>
        ) : (
          <div className="bundle-lockline">
            <Icon name="shield" />
            <span>
              {bundleState === "locked-block"
                ? `Locked: ${toolId} failed the audit (BLOCK). Re-audit a clean build to unlock.`
                : bundleState === "locked-review"
                  ? `Locked: ${toolId} needs human approval (REVIEW). Approve once in the pipeline to unlock.`
                  : "Run an audit below to bundle a verified target server alongside CanaryEye."}
            </span>
          </div>
        )}
      </div>
    </section>
  );
}
