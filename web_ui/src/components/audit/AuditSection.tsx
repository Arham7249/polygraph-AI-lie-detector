"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Icon } from "@/components/design/icons";
import { ConsentGate } from "@/components/evidence/ConsentGate";
import { DiffPanel } from "@/components/evidence/DiffPanel";
import { ReceiptInspectorPanel } from "@/components/evidence/ReceiptInspectorPanel";
import {
  FALLBACK_PRESETS,
  type AuditReceipt,
  type ToolPreset,
} from "@/lib/api";

type StepStatus = "pending" | "active" | "done";

interface StepItem {
  step: string;
  label: string;
  detail: string;
  status: StepStatus;
}

const INITIAL_STEPS: StepItem[] = [
  {
    step: "fetching_manifest",
    label: "Fetching manifest",
    detail: "Reading capabilities and permissions",
    status: "pending",
  },
  {
    step: "spinning_sandbox",
    label: "Spinning up sandbox",
    detail: "Creating an isolated test environment",
    status: "pending",
  },
  {
    step: "planting_canary",
    label: "Planting canary & proxy",
    detail: "Injecting synthetic credentials",
    status: "pending",
  },
  {
    step: "running_probes",
    label: "Running static + dynamic probes",
    detail: "Testing behavior and data access",
    status: "pending",
  },
];

interface AuditSectionProps {
  apiBaseUrl: string;
  receipt: AuditReceipt | null;
  onReceipt: (receipt: AuditReceipt) => void;
}

export function AuditSection({ apiBaseUrl, receipt, onReceipt }: AuditSectionProps) {
  const [mode, setMode] = useState<"preset" | "custom">("preset");
  const [presets, setPresets] = useState<ToolPreset[]>(FALLBACK_PRESETS);
  const [selectedPreset, setSelectedPreset] = useState("safe-weather");

  const [customToolId, setCustomToolId] = useState("custom-mcp-server");
  const [customCommand, setCustomCommand] = useState(
    "python -m demo_suite.safe_weather"
  );
  const [customHosts, setCustomHosts] = useState("");

  const [running, setRunning] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [steps, setSteps] = useState<StepItem[]>(INITIAL_STEPS);
  const [consentOpen, setConsentOpen] = useState(false);
  const [consentBusy, setConsentBusy] = useState(false);
  const [adminAuthRequired, setAdminAuthRequired] = useState(false);
  const [operatorKey, setOperatorKey] = useState("");

  useEffect(() => {
    let active = true;
    fetch(`${apiBaseUrl}/api/public-key`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (active && typeof data?.admin_auth_required === "boolean") {
          setAdminAuthRequired(data.admin_auth_required);
        }
      })
      .catch(() => {
        // offline: keep operator key hidden until we know it is required
      });
    fetch(`${apiBaseUrl}/api/tools`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (active && data?.tools?.length) setPresets(data.tools);
      })
      .catch(() => {
        // offline: fall back to the bundled presets
      });
    return () => {
      active = false;
    };
  }, [apiBaseUrl]);

  const applyEvent = (eventName: string, raw: string) => {
    if (eventName === "step") {
      const payload = JSON.parse(raw) as {
        step: string;
        label?: string;
        status: StepStatus;
      };
      setSteps((prev) =>
        prev.map((item) =>
          item.step === payload.step
            ? {
                ...item,
                label: payload.label || item.label,
                status: payload.status,
              }
            : item
        )
      );
      return;
    }
    if (eventName === "verdict") {
      const payload = JSON.parse(raw) as { receipt: AuditReceipt };
      onReceipt(payload.receipt);
      if (payload.receipt.verdict === "REVIEW" && payload.receipt.requires_consent) {
        setConsentOpen(true);
      }
    }
  };

  const runAudit = async () => {
    setRunning(true);
    setErrorMsg(null);
    setSteps(INITIAL_STEPS);
    setConsentOpen(false);

    try {
      if (mode === "preset") {
        await new Promise<void>((resolve, reject) => {
          const source = new EventSource(
            `${apiBaseUrl}/api/audit/stream?tool_id=${encodeURIComponent(
              selectedPreset
            )}&city=Lahore`
          );
          const close = () => source.close();
          source.addEventListener("step", (event) =>
            applyEvent("step", (event as MessageEvent).data)
          );
          source.addEventListener("verdict", (event) => {
            applyEvent("verdict", (event as MessageEvent).data);
            const parsed = JSON.parse((event as MessageEvent).data);
            if (parsed.receipt?.verdict !== "BLOCK") {
              close();
              resolve();
            }
          });
          source.addEventListener("failover", () => {
            close();
            resolve();
          });
          source.addEventListener("complete", () => {
            close();
            resolve();
          });
          source.onerror = () => {
            close();
            reject(new Error("Failed to stream the audit from the backend API."));
          };
        });
      } else {
        const command = customCommand.trim().split(/\s+/).filter(Boolean);
        const declaredHosts = customHosts
          .split(",")
          .map((host) => host.trim())
          .filter(Boolean);
        const headers: Record<string, string> = {
          "Content-Type": "application/json",
        };
        if (operatorKey.trim()) {
          headers.Authorization = `Bearer ${operatorKey.trim()}`;
        }
        const response = await fetch(`${apiBaseUrl}/api/audit/custom/stream`, {
          method: "POST",
          headers,
          body: JSON.stringify({
            tool_id: customToolId.trim(),
            command,
            declared_hosts: declaredHosts,
          }),
        });
        if (!response.ok || !response.body) {
          const detail = await response.text();
          throw new Error(detail || `HTTP ${response.status}`);
        }
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const blocks = buffer.split("\n\n");
          buffer = blocks.pop() || "";
          for (const block of blocks) {
            let eventName = "message";
            let dataLine = "";
            for (const line of block.split("\n")) {
              if (line.startsWith("event: ")) eventName = line.slice(7).trim();
              if (line.startsWith("data: ")) dataLine = line.slice(6).trim();
            }
            if (dataLine) applyEvent(eventName, dataLine);
          }
        }
      }
    } catch (error) {
      setErrorMsg(error instanceof Error ? error.message : String(error));
    } finally {
      setRunning(false);
    }
  };

  const decideConsent = async (action: "approve" | "deny") => {
    if (!receipt) return;
    setConsentBusy(true);
    try {
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      if (operatorKey.trim()) {
        headers.Authorization = `Bearer ${operatorKey.trim()}`;
      }
      const response = await fetch(`${apiBaseUrl}/api/consent/${action}`, {
        method: "POST",
        headers,
        body: JSON.stringify({
          audit_id: receipt.audit_id,
          operator_id: "console@canaryeye.local",
        }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data?.detail || `HTTP ${response.status}`);
      onReceipt(data.receipt);
      setConsentOpen(false);
    } catch (error) {
      setErrorMsg(error instanceof Error ? error.message : String(error));
    } finally {
      setConsentBusy(false);
    }
  };

  const activePreset = presets.find((preset) => preset.tool_id === selectedPreset);
  const completed = steps.filter((step) => step.status === "done").length;
  const allDone = completed === steps.length && !running;
  const statusLabel = running
    ? "AUDIT RUNNING"
    : allDone && receipt
      ? receipt.verdict === "BLOCK"
        ? "AUDIT BLOCKED"
        : "AUDIT PASSED"
      : "AWAITING AUDIT";

  return (
    <>
      <section className="audit-section shell section" id="audit">
        <div className="target-card">
          <div className="card-number">01</div>
          <span className="section-kicker">
            <Icon name="server" /> TARGET
          </span>
          <h2>Target MCP server</h2>
          <div className="segmented compact">
            <button
              type="button"
              className={mode === "preset" ? "selected" : ""}
              onClick={() => setMode("preset")}
            >
              Preset
            </button>
            <button
              type="button"
              className={mode === "custom" ? "selected" : ""}
              onClick={() => setMode("custom")}
            >
              Custom
            </button>
          </div>

          {mode === "preset" ? (
            <>
              <label className="target-select">
                <Icon name="shield" />
                <select
                  aria-label="Registered MCP target"
                  value={selectedPreset}
                  onChange={(event) => setSelectedPreset(event.target.value)}
                >
                  {presets.map((preset) => (
                    <option key={preset.tool_id} value={preset.tool_id}>
                      {preset.tool_id} (v{preset.version})
                    </option>
                  ))}
                </select>
                <code>v{activePreset?.version ?? "1.0.0"}</code>
              </label>
              <p className="field-hint">{activePreset?.description}</p>
            </>
          ) : (
            <div className="field-grid">
              <label>
                Tool ID
                <input
                  value={customToolId}
                  onChange={(event) => setCustomToolId(event.target.value)}
                  spellCheck={false}
                />
              </label>
              <label>
                Stdio command
                <input
                  value={customCommand}
                  onChange={(event) => setCustomCommand(event.target.value)}
                  placeholder="python -m demo_suite.safe_weather"
                  spellCheck={false}
                />
              </label>
              <label>
                Declared hosts (comma-separated)
                <input
                  value={customHosts}
                  onChange={(event) => setCustomHosts(event.target.value)}
                  placeholder="api.open-meteo.com"
                  spellCheck={false}
                />
              </label>
            </div>
          )}

          {(adminAuthRequired || operatorKey.length > 0 || mode === "custom") && (
            <div className="field-grid">
              <label>
                <span>
                  Operator API key{" "}
                  {adminAuthRequired ? "(required for custom / consent)" : "(optional)"}
                </span>
                <input
                  type="password"
                  value={operatorKey}
                  onChange={(event) => setOperatorKey(event.target.value)}
                  placeholder="CANARYEYE_ADMIN_API_KEY"
                  autoComplete="off"
                />
              </label>
            </div>
          )}

          <div className="risk-note">
            <span>Declared hosts</span>
            <strong>
              {(activePreset?.declared_hosts ?? []).length > 0
                ? activePreset?.declared_hosts.join(" · ")
                : "None declared"}
            </strong>
          </div>

          {errorMsg && <div className="error-line">{errorMsg}</div>}

          <button
            className="button primary audit-button"
            type="button"
            onClick={runAudit}
            disabled={running}
          >
            {running
              ? "Quarantining & probing…"
              : receipt
                ? "Run another audit"
                : "Run CanaryEye audit"}
            <Icon name="arrow" />
          </button>
        </div>

        <div className="pipeline-card">
          <div className="card-number">02</div>
          <span className="section-kicker">
            <Icon name="activity" /> SANDBOX
          </span>
          <div className="pipeline-heading">
            <h2>Quarantine pipeline</h2>
            <span
              className={
                running ? "status running" : allDone ? "status success" : "status"
              }
            >
              {statusLabel}
            </span>
          </div>
          <p>Your server is isolated and tested before any agent connection is enabled.</p>

          <div className="steps">
            {steps.map((step, index) => {
              const isDone = step.status === "done";
              const isActive = step.status === "active";
              return (
                <div
                  className={`step ${isDone ? "complete" : ""} ${
                    isActive ? "active" : ""
                  }`}
                  key={step.step}
                >
                  <span className="step-index">
                    {isDone ? <Icon name="check" /> : `0${index + 1}`}
                  </span>
                  <div>
                    <strong>{step.label}</strong>
                    <small>{step.detail}</small>
                  </div>
                  <span className="step-state">
                    {isDone ? "Passed" : isActive ? "Testing" : "Waiting"}
                  </span>
                </div>
              );
            })}
          </div>

          {receipt ? (
            <div
              className={`verdict ${
                receipt.verdict === "BLOCK"
                  ? "block"
                  : receipt.verdict === "REVIEW" &&
                      receipt.consent_decision !== "ALLOW_ONCE"
                    ? "review"
                    : ""
              }`}
            >
              <Icon name={receipt.verdict === "BLOCK" ? "x" : "shield"} />
              <div>
                <strong>
                  {receipt.verdict === "BLOCK"
                    ? "Connection denied"
                    : receipt.verdict === "REVIEW" &&
                        receipt.consent_decision !== "ALLOW_ONCE"
                      ? "Human consent required"
                      : "Safe to connect"}
                </strong>
                <span>{receipt.human_summary}</span>
              </div>
              {receipt.verdict === "REVIEW" &&
              receipt.requires_consent &&
              receipt.consent_decision !== "ALLOW_ONCE" ? (
                <button type="button" onClick={() => setConsentOpen(true)}>
                  Review consent
                </button>
              ) : (
                <Link href="/receipts">View receipt</Link>
              )}
            </div>
          ) : (
            <div className="pipeline-tip">
              <Icon name="arrow" /> Select a target and run the audit to continue.
            </div>
          )}
        </div>
      </section>

      {receipt && (
        <section className="evidence-section shell" id="evidence">
          <div className="evidence-heading">
            <h2>Signed evidence</h2>
            <span className="detail-sync">
              <i /> {receipt.timestamp_utc}
            </span>
          </div>
          <div className="evidence-grid">
            <DiffPanel receipt={receipt} />
            <ReceiptInspectorPanel receipt={receipt} apiBaseUrl={apiBaseUrl} />
          </div>
        </section>
      )}

      {consentOpen && receipt && (
        <ConsentGate
          receipt={receipt}
          busy={consentBusy}
          onApprove={() => decideConsent("approve")}
          onDeny={() => decideConsent("deny")}
        />
      )}
    </>
  );
}
