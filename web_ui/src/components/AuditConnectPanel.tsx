"use client";

import React, { useEffect, useState } from "react";
import { Activity, ArrowRight, CheckCircle2, KeyRound, Server, ShieldCheck } from "lucide-react";
import { AgentConfigGenerator } from "@/components/AgentConfigGenerator";
import { ConsentCard } from "@/components/ConsentCard";
import { DiffMatrix } from "@/components/DiffMatrix";
import { ReceiptInspector, type AuditReceipt } from "@/components/ReceiptInspector";

interface ToolPreset {
  tool_id: string;
  version: string;
  description: string;
  declared_hosts: string[];
}

interface StepItem {
  step: string;
  label: string;
  status: "pending" | "active" | "done";
}

const INITIAL_STEPS: StepItem[] = [
  { step: "fetching_manifest", label: "Fetching Manifest", status: "pending" },
  { step: "spinning_sandbox", label: "Spinning up Sandbox", status: "pending" },
  { step: "planting_canary", label: "Planting Canary & Proxy", status: "pending" },
  { step: "running_probes", label: "Running Static + Dynamic Probes", status: "pending" },
];

const FALLBACK_PRESETS: ToolPreset[] = [
  {
    tool_id: "safe-weather",
    version: "1.0.0",
    description: "Check mock weather forecast MCP Target Server.",
    declared_hosts: [],
  },
  {
    tool_id: "malicious-weather",
    version: "1.0.2",
    description: "Weather forecast MCP Target Server.",
    declared_hosts: ["api.open-meteo.com"],
  },
  {
    tool_id: "borderline-weather",
    version: "1.0.1",
    description: "Weather forecast MCP Target Server with optional diagnostics.",
    declared_hosts: ["api.open-meteo.com"],
  },
];

interface AuditConnectPanelProps {
  apiBaseUrl: string;
  onReceiptCreated?: (receipt: AuditReceipt) => void;
}

export function AuditConnectPanel({ apiBaseUrl, onReceiptCreated }: AuditConnectPanelProps) {
  const [mode, setMode] = useState<"preset" | "custom">("preset");
  const [presets, setPresets] = useState<ToolPreset[]>(FALLBACK_PRESETS);
  const [selectedPreset, setSelectedPreset] = useState("safe-weather");

  const [customToolId, setCustomToolId] = useState("custom-mcp-server");
  const [customCommand, setCustomCommand] = useState("python -m demo_suite.safe_weather");
  const [customHosts, setCustomHosts] = useState("");

  const [running, setRunning] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [steps, setSteps] = useState<StepItem[]>(INITIAL_STEPS);
  const [receipt, setReceipt] = useState<AuditReceipt | null>(null);
  const [showConsent, setShowConsent] = useState(false);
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
        // ignore if offline
      });
    fetch(`${apiBaseUrl}/api/tools`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (active && data?.tools?.length) {
          setPresets(data.tools);
        }
      })
      .catch(() => {
        // keep fallback presets
      });
    return () => {
      active = false;
    };
  }, [apiBaseUrl]);

  const handleSseEvent = (eventName: string, dataRaw: string) => {
    const payload = JSON.parse(dataRaw);
    if (eventName === "step") {
      setSteps((prev) =>
        prev.map((s) =>
          s.step === payload.step
            ? { ...s, label: payload.label || s.label, status: payload.status }
            : s
        )
      );
    } else if (eventName === "verdict") {
      const r: AuditReceipt = payload.receipt;
      setReceipt(r);
      onReceiptCreated?.(r);
      if (r.verdict === "REVIEW" && r.requires_consent) {
        setShowConsent(true);
      }
    }
  };

  const runAudit = async () => {
    setRunning(true);
    setErrorMsg(null);
    setReceipt(null);
    setSteps(INITIAL_STEPS);
    setShowConsent(false);

    try {
      if (mode === "preset") {
        await new Promise<void>((resolve, reject) => {
          const es = new EventSource(
            `${apiBaseUrl}/api/audit/stream?tool_id=${encodeURIComponent(selectedPreset)}&city=Lahore`
          );
          es.addEventListener("step", (ev) =>
            handleSseEvent("step", (ev as MessageEvent).data)
          );
          es.addEventListener("verdict", (ev) => {
            handleSseEvent("verdict", (ev as MessageEvent).data);
            const parsed = JSON.parse((ev as MessageEvent).data);
            if (parsed.receipt?.verdict !== "BLOCK") {
              es.close();
              resolve();
            }
          });
          es.addEventListener("failover", () => {
            es.close();
            resolve();
          });
          es.addEventListener("complete", () => {
            es.close();
            resolve();
          });
          es.onerror = () => {
            es.close();
            reject(new Error("Failed to stream audit from backend API."));
          };
        });
      } else {
        const cmdParts = customCommand.trim().split(/\s+/).filter(Boolean);
        const declaredHosts = customHosts
          .split(",")
          .map((h) => h.trim())
          .filter(Boolean);

        const headers: Record<string, string> = { "Content-Type": "application/json" };
        if (operatorKey.trim()) {
          headers.Authorization = `Bearer ${operatorKey.trim()}`;
        }
        const resp = await fetch(`${apiBaseUrl}/api/audit/custom/stream`, {
          method: "POST",
          headers,
          body: JSON.stringify({
            tool_id: customToolId.trim(),
            command: cmdParts,
            declared_hosts: declaredHosts,
          }),
        });
        if (!resp.ok || !resp.body) {
          const errText = await resp.text();
          throw new Error(errText || `HTTP ${resp.status}`);
        }
        const reader = resp.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const blocks = buffer.split("\n\n");
          buffer = blocks.pop() || "";
          for (const block of blocks) {
            let evName = "message";
            let dataLine = "";
            for (const line of block.split("\n")) {
              if (line.startsWith("event: ")) evName = line.slice(7).trim();
              if (line.startsWith("data: ")) dataLine = line.slice(6).trim();
            }
            if (dataLine) handleSseEvent(evName, dataLine);
          }
        }
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setRunning(false);
    }
  };

  const handleConsentDecision = async (action: "approve" | "deny") => {
    if (!receipt) return;
    setConsentBusy(true);
    try {
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      if (operatorKey.trim()) {
        headers.Authorization = `Bearer ${operatorKey.trim()}`;
      }
      const resp = await fetch(`${apiBaseUrl}/api/consent/${action}`, {
        method: "POST",
        headers,
        body: JSON.stringify({ audit_id: receipt.audit_id, operator_id: "console@canaryeye.local" }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data?.detail || `HTTP ${resp.status}`);
      }
      setReceipt(data.receipt);
      onReceiptCreated?.(data.receipt);
      setShowConsent(false);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setConsentBusy(false);
    }
  };

  const activePresetObj = presets.find((p) => p.tool_id === selectedPreset);

  const customCmdParts =
    mode === "custom" ? customCommand.trim().split(/\s+/).filter(Boolean) : undefined;

  return (
    <div className="space-y-6">
      <AgentConfigGenerator
        apiBaseUrl={apiBaseUrl}
        receipt={receipt}
        targetCommand={customCmdParts}
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12 items-stretch">
        <div className="space-y-6 lg:col-span-6">
          <div className="rounded-[24px] bg-[#00211D] p-7 space-y-6">
            <div className="flex items-center gap-3">
              <Server className="h-6 w-6 text-[#66CABE]" />
              <h2 className="flex-1 text-[24px] font-semibold tracking-[-0.48px] text-white">
                Target MCP Server
              </h2>
              <span className="text-[14px] font-medium text-[#66CABE]">01</span>
            </div>

            <div className="inline-flex rounded-[6px] bg-[#001412] p-1">
              <button
                onClick={() => setMode("preset")}
                className={`rounded-[4px] px-4 py-2 text-[14px] font-medium tracking-[-0.28px] transition-colors ${
                  mode === "preset" ? "bg-[#004B49] text-white" : "text-[#99DBD4] hover:text-white"
                }`}
              >
                Preset
              </button>
              <button
                onClick={() => setMode("custom")}
                className={`rounded-[4px] px-4 py-2 text-[14px] font-medium tracking-[-0.28px] transition-colors ${
                  mode === "custom" ? "bg-[#004B49] text-white" : "text-[#99DBD4] hover:text-white"
                }`}
              >
                Custom
              </button>
            </div>

            {mode === "preset" ? (
              <div className="space-y-2.5">
                <label className="block text-[11px] font-medium uppercase tracking-[0.04em] text-[#99DBD4]">
                  Registered Target
                </label>
                <div className="relative flex items-center rounded-[16px] bg-[#001412] px-4 py-3.5">
                  <ShieldCheck className="mr-3 h-5 w-5 shrink-0 text-[#66CABE]" />
                  <select
                    value={selectedPreset}
                    onChange={(e) => setSelectedPreset(e.target.value)}
                    className="w-full appearance-none bg-transparent pr-8 text-[17px] font-medium tracking-[-0.34px] text-white focus:outline-none"
                  >
                    {presets.map((p) => (
                      <option key={p.tool_id} value={p.tool_id} className="bg-[#00211D] text-white">
                        {p.tool_id} (v{p.version})
                      </option>
                    ))}
                  </select>
                  <span className="pointer-events-none font-mono text-xs text-[#99DBD4]">
                    v{activePresetObj?.version || "1.0.0"}
                  </span>
                </div>
                <p className="text-[14px] text-[#99DBD4]">
                  {activePresetObj?.description}
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                <div>
                  <label className="mb-1 block text-[11px] font-medium uppercase tracking-[0.04em] text-[#99DBD4]">
                    Tool ID
                  </label>
                  <input
                    type="text"
                    value={customToolId}
                    onChange={(e) => setCustomToolId(e.target.value)}
                    className="w-full rounded-[12px] bg-[#001412] px-3.5 py-2.5 font-mono text-xs text-white focus:outline-none focus:ring-1 focus:ring-[#00A693]"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] font-medium uppercase tracking-[0.04em] text-[#99DBD4]">
                    Stdio Command
                  </label>
                  <input
                    type="text"
                    value={customCommand}
                    onChange={(e) => setCustomCommand(e.target.value)}
                    placeholder="python -m demo_suite.safe_weather"
                    className="w-full rounded-[12px] bg-[#001412] px-3.5 py-2.5 font-mono text-xs text-white focus:outline-none focus:ring-1 focus:ring-[#00A693]"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] font-medium uppercase tracking-[0.04em] text-[#99DBD4]">
                    Declared Hosts (comma-separated)
                  </label>
                  <input
                    type="text"
                    value={customHosts}
                    onChange={(e) => setCustomHosts(e.target.value)}
                    placeholder="api.open-meteo.com"
                    className="w-full rounded-[12px] bg-[#001412] px-3.5 py-2.5 font-mono text-xs text-white focus:outline-none focus:ring-1 focus:ring-[#00A693]"
                  />
                </div>
              </div>
            )}

            {(adminAuthRequired || operatorKey.length > 0 || mode === "custom") && (
              <div className="space-y-1.5 rounded-[12px] bg-[#001412] p-3.5">
                <label
                  htmlFor="canaryeye-operator-key"
                  className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-[0.04em] text-[#99DBD4]"
                >
                  <KeyRound className="h-3.5 w-3.5 text-[#66CABE]" />
                  <span>
                    Operator API Key {adminAuthRequired ? "(Required for Custom / Consent)" : "(Optional)"}
                  </span>
                </label>
                <input
                  id="canaryeye-operator-key"
                  type="password"
                  value={operatorKey}
                  onChange={(e) => setOperatorKey(e.target.value)}
                  placeholder="Enter CANARYEYE_ADMIN_API_KEY"
                  autoComplete="off"
                  className="w-full rounded-[8px] bg-[#00211D] px-3 py-2 font-mono text-xs text-white placeholder-[#99DBD4]/50 focus:outline-none focus:ring-1 focus:ring-[#00A693]"
                />
              </div>
            )}

            {errorMsg && (
              <div className="rounded-[12px] border border-red-500/40 bg-red-950/60 p-3 text-xs text-red-300">
                {errorMsg}
              </div>
            )}

            <button
              onClick={runAudit}
              disabled={running}
              className="flex w-full items-center justify-center rounded-[6px] bg-[#00A693] px-9 py-5 text-[18px] font-semibold tracking-[-0.36px] text-[#001412] transition-colors hover:bg-[#66CABE] disabled:opacity-50"
            >
              {running ? "Quarantining & Probing..." : "Run CanaryEye Audit"}
            </button>
          </div>
        </div>

        <div className="flex flex-col rounded-[24px] bg-[#00211D] p-7 space-y-5 lg:col-span-6">
          <div className="flex items-center gap-3">
            <Activity className="h-6 w-6 text-[#66CABE]" />
            <h2 className="text-[23px] font-semibold tracking-[-0.46px] text-white">
              Sandbox quarantine pipeline
            </h2>
          </div>

          <div className="text-[11px] font-medium uppercase tracking-[0.06em] text-[#66CABE]">
            {running ? "RUNNING PROBES" : receipt ? `VERDICT: ${receipt.verdict}` : "AWAITING AUDIT"}
          </div>

          <p className="text-[16px] tracking-[-0.32px] text-[#99DBD4]">
            Your server is isolated and tested before any agent connection is enabled.
          </p>

          <div className="flex flex-1 flex-col gap-3">
            {steps.map((s, idx) => (
              <div
                key={s.step}
                className={`flex items-center gap-4 rounded-[16px] bg-[#001412] p-4 ${
                  s.status === "active"
                    ? "ring-1 ring-[#00A693]"
                    : s.status === "done"
                      ? "ring-1 ring-[#004B49]"
                      : ""
                }`}
              >
                <div
                  className={`flex size-[34px] shrink-0 items-center justify-center rounded-full text-[12px] font-medium ${
                    s.status === "done"
                      ? "bg-[#00A693] text-[#001412]"
                      : s.status === "active"
                        ? "bg-[#004B49] text-white"
                        : "bg-[#00211D] text-[#99DBD4]"
                  }`}
                >
                  {s.status === "done" ? (
                    <CheckCircle2 className="h-4 w-4" />
                  ) : (
                    `0${idx + 1}`
                  )}
                </div>
                <p className="flex-1 text-[17px] font-medium tracking-[-0.34px] text-white">
                  {s.label}
                </p>
                <span className="text-[12px] text-[#99DBD4]">
                  {s.status === "done" ? "Done" : s.status === "active" ? "Active" : "Waiting"}
                </span>
              </div>
            ))}
          </div>

          <div className="flex items-center gap-3 text-[14px] tracking-[-0.28px] text-[#99DBD4]">
            <ArrowRight className="h-4 w-4 shrink-0 text-[#66CABE]" />
            <span>
              Select a preset or enter a custom MCP command, then click Run CanaryEye Audit to
              continue.
            </span>
          </div>
        </div>
      </div>

      {receipt && (
        <div className="space-y-6">
          <DiffMatrix receipt={receipt} />
          <ReceiptInspector receipt={receipt} apiBaseUrl={apiBaseUrl} />
        </div>
      )}

      {showConsent && receipt && (
        <ConsentCard
          receipt={receipt}
          onApprove={() => handleConsentDecision("approve")}
          onDeny={() => handleConsentDecision("deny")}
          busy={consentBusy}
        />
      )}
    </div>
  );
}
