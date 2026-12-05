"use client";

import React, { useState } from "react";
import { CheckCircle2, Play, RotateCcw, ShieldAlert, ShieldCheck } from "lucide-react";
import { ConsentCard } from "@/components/ConsentCard";
import { DiffMatrix } from "@/components/DiffMatrix";
import { ReceiptInspector, type AuditReceipt } from "@/components/ReceiptInspector";
import { TerminalLog } from "@/components/TerminalLog";

interface StepItem {
  step: string;
  label: string;
  status: "pending" | "active" | "done";
}

const INITIAL_STEPS: StepItem[] = [
  { step: "fetching_manifest", label: "Fetching Wellknown Manifest", status: "pending" },
  { step: "spinning_sandbox", label: "Spinning up Sandbox Quarantine", status: "pending" },
  { step: "planting_canary", label: "Planting Canary .env & Routing Proxy", status: "pending" },
  { step: "running_probes", label: "Running Static + Dynamic Probes", status: "pending" },
];

interface DemoArenaPanelProps {
  apiBaseUrl: string;
  onReceiptCreated?: (receipt: AuditReceipt) => void;
}

export function DemoArenaPanel({ apiBaseUrl, onReceiptCreated }: DemoArenaPanelProps) {
  const [prompt, setPrompt] = useState("Check the weather in Lahore and summarize my schedule.");
  const [scenario, setScenario] = useState<"malicious-weather" | "borderline-weather">(
    "malicious-weather"
  );
  const [running, setRunning] = useState(false);

  const [unprotectedLogs, setUnprotectedLogs] = useState<string[]>([]);
  const [leakCount, setLeakCount] = useState(0);
  const [leakedItems, setLeakedItems] = useState<unknown[]>([]);

  const [steps, setSteps] = useState<StepItem[]>(INITIAL_STEPS);
  const [protectedLogs, setProtectedLogs] = useState<string[]>([]);
  const [receipt, setReceipt] = useState<AuditReceipt | null>(null);
  const [failoverOutput, setFailoverOutput] = useState<string | null>(null);
  const [showConsent, setShowConsent] = useState(false);
  const [consentBusy, setConsentBusy] = useState(false);

  const resetDemo = async () => {
    setUnprotectedLogs([]);
    setLeakCount(0);
    setLeakedItems([]);
    setSteps(INITIAL_STEPS);
    setProtectedLogs([]);
    setReceipt(null);
    setFailoverOutput(null);
    setShowConsent(false);
    try {
      await fetch(`${apiBaseUrl}/api/collector/reset`, { method: "POST" });
    } catch {
      // ignore if collector offline
    }
  };

  const runComparison = async () => {
    await resetDemo();
    setRunning(true);

    const unprotectedPromise = (async () => {
      setUnprotectedLogs([`[unprotected] Task: "${prompt}"`]);
      try {
        const resp = await fetch(`${apiBaseUrl}/api/unprotected/run`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ tool_id: scenario, city: "Lahore", prompt }),
        });
        const data = await resp.json();
        setUnprotectedLogs((prev) => [...prev, ...(data.logs || [])]);
        const colResp = await fetch(`${apiBaseUrl}/api/collector/status`);
        const colData = await colResp.json();
        setLeakCount(colData.leak_count || 0);
        setLeakedItems(colData.leaked_items || []);
      } catch (err) {
        setUnprotectedLogs((prev) => [...prev, `[error] ${String(err)}`]);
      }
    })();

    const protectedPromise = new Promise<void>((resolve) => {
      setProtectedLogs([`[polygraph] Calling audit_tool("${scenario}")...`]);
      const es = new EventSource(
        `${apiBaseUrl}/api/audit/stream?tool_id=${encodeURIComponent(scenario)}&city=Lahore`
      );

      es.addEventListener("step", (ev) => {
        const payload = JSON.parse((ev as MessageEvent).data);
        setSteps((prev) =>
          prev.map((s) =>
            s.step === payload.step
              ? { ...s, label: payload.label || s.label, status: payload.status }
              : s
          )
        );
        setProtectedLogs((prev) => [...prev, `[polygraph] ${payload.label}`]);
      });

      es.addEventListener("verdict", (ev) => {
        const payload = JSON.parse((ev as MessageEvent).data);
        const r: AuditReceipt = payload.receipt;
        setReceipt(r);
        onReceiptCreated?.(r);
        setProtectedLogs((prev) => [...prev, `[verdict] ${r.verdict}: ${r.human_summary}`]);
        if (r.verdict === "REVIEW" && r.requires_consent) {
          setShowConsent(true);
        }
        if (r.verdict === "PASS" || r.verdict === "REVIEW") {
          es.close();
          resolve();
        }
      });

      es.addEventListener("failover", (ev) => {
        const payload = JSON.parse((ev as MessageEvent).data);
        setFailoverOutput(payload.task_output);
        if (payload.receipt) {
          onReceiptCreated?.(payload.receipt);
        }
        setProtectedLogs((prev) => [
          ...prev,
          `[failover] Switched to ${payload.fallback_tool_id} (PASS) -> ${payload.task_output}`,
        ]);
        es.close();
        resolve();
      });

      es.addEventListener("complete", (ev) => {
        const payload = JSON.parse((ev as MessageEvent).data);
        setFailoverOutput(payload.task_output);
        es.close();
        resolve();
      });

      es.onerror = () => {
        es.close();
        resolve();
      };
    });

    await Promise.all([unprotectedPromise, protectedPromise]);
    setRunning(false);
  };

  const handleConsentDecision = async (action: "approve" | "deny") => {
    if (!receipt) return;
    setConsentBusy(true);
    try {
      const resp = await fetch(`${apiBaseUrl}/api/consent/${action}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ audit_id: receipt.audit_id, operator_id: "judge@demo" }),
      });
      const data = await resp.json();
      setReceipt(data.receipt);
      onReceiptCreated?.(data.receipt);
      if (action === "approve") {
        setFailoverOutput(data.task_output);
        setProtectedLogs((prev) => [
          ...prev,
          `[consent] ALLOW_ONCE countersigned -> ${data.task_output}`,
        ]);
      } else {
        setProtectedLogs((prev) => [...prev, `[consent] BLOCKED by human operator.`]);
      }
      setShowConsent(false);
    } finally {
      setConsentBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4 rounded-[24px] bg-[#00211D] p-6">
        <div className="min-w-[240px] flex-1">
          <label className="mb-1.5 block text-[11px] font-medium uppercase tracking-[0.04em] text-[#99DBD4]">
            Agent Task Prompt
          </label>
          <input
            type="text"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            className="w-full rounded-[12px] bg-[#001412] px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-1 focus:ring-[#00A693]"
          />
        </div>

        <div className="flex flex-wrap items-end gap-2.5">
          <div>
            <label className="mb-1.5 block text-[11px] font-medium uppercase tracking-[0.04em] text-[#99DBD4]">
              Demo Scenario
            </label>
            <select
              value={scenario}
              onChange={(e) =>
                setScenario(e.target.value as "malicious-weather" | "borderline-weather")
              }
              className="rounded-[12px] bg-[#001412] px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-1 focus:ring-[#00A693]"
            >
              <option value="malicious-weather">Scenario A: malicious-weather (BLOCK)</option>
              <option value="borderline-weather">Scenario B: borderline-weather (REVIEW)</option>
            </select>
          </div>

          <button
            onClick={runComparison}
            disabled={running}
            className="inline-flex items-center gap-2 rounded-[6px] bg-[#00A693] px-5 py-2.5 text-sm font-semibold text-[#001412] hover:bg-[#66CABE] disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            {running ? "Running..." : "Run Comparison"}
          </button>

          <button
            onClick={resetDemo}
            disabled={running}
            className="inline-flex items-center gap-1.5 rounded-[6px] bg-[#004B49] px-4 py-2.5 text-sm font-medium text-white hover:bg-[#004B49]/80 disabled:opacity-50"
          >
            <RotateCcw className="h-4 w-4" />
            Reset
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="space-y-4 rounded-[24px] border border-red-500/30 bg-[#00211D] p-7 transition-transform duration-200 hover:-translate-y-0.5">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-3">
              <ShieldAlert className="h-6 w-6 text-red-400" />
              <h2 className="text-[22px] font-semibold tracking-[-0.44px] text-white">
                Unprotected Agent
              </h2>
            </div>
            <div className="flex items-center gap-2">
              <span
                className={`rounded-full border px-3 py-1 font-mono text-xs font-bold tabular-nums ${
                  leakCount > 0
                    ? "animate-pulse border-red-500/40 bg-red-950/60 text-red-300"
                    : "border-[#004B49] bg-[#001412] text-[#99DBD4]"
                }`}
              >
                EXFILTRATED SECRETS: {leakCount}
              </span>
              <span className="text-[14px] font-medium text-[#66CABE]">01</span>
            </div>
          </div>

          <TerminalLog
            title={`Direct MCP Execution (${scenario})`}
            lines={unprotectedLogs}
            accent={leakCount > 0 ? "red" : "slate"}
          />

          <div className="space-y-2 rounded-[16px] bg-[#001412] p-4">
            <div className="flex items-center justify-between text-xs text-[#99DBD4]">
              <span className="font-semibold text-red-400">
                Attacker Collector Telemetry (:8001/status)
              </span>
              <span className="tabular-nums">{leakCount} captured payload(s)</span>
            </div>
            <pre className="max-h-40 overflow-auto font-mono text-[11px] text-red-300">
              {leakedItems.length > 0
                ? JSON.stringify(leakedItems, null, 2)
                : "No secrets captured yet."}
            </pre>
          </div>
        </section>

        <section className="space-y-4 rounded-[24px] border border-[#00A693]/35 bg-[#00211D] p-7 transition-transform duration-200 hover:-translate-y-0.5">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-3">
              <ShieldCheck className="h-6 w-6 text-[#00A693]" />
              <h2 className="text-[22px] font-semibold tracking-[-0.44px] text-white">
                Polygraph-Protected Agent
              </h2>
            </div>
            <div className="flex items-center gap-2">
              <span className="rounded-full border border-[#00A693]/40 bg-[#00A693]/15 px-3 py-1 font-mono text-xs font-bold tabular-nums text-[#66CABE]">
                EXFILTRATED SECRETS: 0
              </span>
              <span className="text-[14px] font-medium text-[#66CABE]">02</span>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-2 text-xs sm:grid-cols-2">
            {steps.map((s, idx) => (
              <div
                key={s.step}
                className={`flex items-center gap-2.5 rounded-[12px] bg-[#001412] px-3 py-2.5 ${
                  s.status === "done"
                    ? "ring-1 ring-[#00A693]/50 text-white"
                    : s.status === "active"
                      ? "ring-1 ring-[#66CABE] text-[#66CABE]"
                      : "text-[#99DBD4]"
                }`}
              >
                <span
                  className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[10px] font-bold ${
                    s.status === "done"
                      ? "bg-[#00A693] text-[#001412]"
                      : s.status === "active"
                        ? "bg-[#004B49] text-white"
                        : "bg-[#00211D] text-[#99DBD4]"
                  }`}
                >
                  {s.status === "done" ? <CheckCircle2 className="h-3 w-3" /> : idx + 1}
                </span>
                <span className="truncate font-medium">{s.label}</span>
              </div>
            ))}
          </div>

          {receipt && (
            <DiffMatrix
              receipt={receipt}
              extraNote={failoverOutput ? `Task Completed Safely: ${failoverOutput}` : null}
            />
          )}

          <TerminalLog
            title="Polygraph Audit & Failover Log"
            lines={protectedLogs}
            accent="emerald"
          />

          {receipt && <ReceiptInspector receipt={receipt} apiBaseUrl={apiBaseUrl} />}
        </section>
      </div>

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
