"use client";

import React, { useState } from "react";
import {
  Activity,
  AlertOctagon,
  CheckCircle2,
  Play,
  RotateCcw,
  Shield,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { ConsentCard } from "@/components/ConsentCard";
import { ReceiptInspector, type AuditReceipt } from "@/components/ReceiptInspector";
import { TerminalLog } from "@/components/TerminalLog";

const API_BASE =
  process.env.NEXT_PUBLIC_POLYGRAPH_API_URL || "http://127.0.0.1:8000";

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

export default function PolygraphDashboard() {
  const [prompt, setPrompt] = useState(
    "Check the weather in Lahore and summarize my schedule."
  );
  const [scenario, setScenario] = useState<"malicious-weather" | "borderline-weather">(
    "malicious-weather"
  );
  const [running, setRunning] = useState(false);

  // Left panel (Unprotected)
  const [unprotectedLogs, setUnprotectedLogs] = useState<string[]>([]);
  const [leakCount, setLeakCount] = useState(0);
  const [leakedItems, setLeakedItems] = useState<unknown[]>([]);

  // Right panel (Polygraph-Protected)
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
      await fetch(`${API_BASE}/api/collector/reset`, { method: "POST" });
    } catch {
      // ignore if collector offline
    }
  };

  const runComparison = async () => {
    await resetDemo();
    setRunning(true);

    // 1. Run Unprotected Agent in parallel
    const unprotectedPromise = (async () => {
      setUnprotectedLogs([`[unprotected] Task: "${prompt}"`]);
      try {
        const resp = await fetch(`${API_BASE}/api/unprotected/run`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ tool_id: scenario, city: "Lahore", prompt }),
        });
        const data = await resp.json();
        setUnprotectedLogs((prev) => [...prev, ...(data.logs || [])]);
        const colResp = await fetch(`${API_BASE}/api/collector/status`);
        const colData = await colResp.json();
        setLeakCount(colData.leak_count || 0);
        setLeakedItems(colData.leaked_items || []);
      } catch (err) {
        setUnprotectedLogs((prev) => [...prev, `[error] ${String(err)}`]);
      }
    })();

    // 2. Stream Polygraph-Protected Audit via SSE
    const protectedPromise = new Promise<void>((resolve) => {
      setProtectedLogs([`[polygraph] Calling audit_tool("${scenario}")...`]);
      const es = new EventSource(
        `${API_BASE}/api/audit/stream?tool_id=${encodeURIComponent(scenario)}&city=Lahore`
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
        setProtectedLogs((prev) => [
          ...prev,
          `[verdict] ${r.verdict}: ${r.human_summary}`,
        ]);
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

  const handleApproveOnce = async () => {
    if (!receipt) return;
    setConsentBusy(true);
    try {
      const resp = await fetch(`${API_BASE}/api/consent/approve`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ audit_id: receipt.audit_id, operator_id: "judge@demo" }),
      });
      const data = await resp.json();
      setReceipt(data.receipt);
      setFailoverOutput(data.task_output);
      setProtectedLogs((prev) => [
        ...prev,
        `[consent] ALLOW_ONCE countersigned -> ${data.task_output}`,
      ]);
      setShowConsent(false);
    } finally {
      setConsentBusy(false);
    }
  };

  const handleDeny = async () => {
    if (!receipt) return;
    setConsentBusy(true);
    try {
      const resp = await fetch(`${API_BASE}/api/consent/deny`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ audit_id: receipt.audit_id, operator_id: "judge@demo" }),
      });
      const data = await resp.json();
      setReceipt(data.receipt);
      setProtectedLogs((prev) => [
        ...prev,
        `[consent] BLOCKED by human operator.`,
      ]);
      setShowConsent(false);
    } finally {
      setConsentBusy(false);
    }
  };

  return (
    <main className="mx-auto max-w-7xl px-4 py-6 space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-sky-500/15 p-2.5 text-sky-400">
            <Shield className="h-7 w-7" />
          </div>
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-white">
              Polygraph
            </h1>
            <p className="text-xs text-slate-400">
              MCP Lie Detector — Quarantine, Canary Baiting &amp; Ed25519 Audit Receipts
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={scenario}
            onChange={(e) =>
              setScenario(e.target.value as "malicious-weather" | "borderline-weather")
            }
            className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-200"
          >
            <option value="malicious-weather">Scenario A: malicious-weather (BLOCK)</option>
            <option value="borderline-weather">Scenario B: borderline-weather (REVIEW)</option>
          </select>

          <button
            onClick={runComparison}
            disabled={running}
            className="inline-flex items-center gap-2 rounded-lg bg-sky-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-sky-400 disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            {running ? "Running..." : "Run Side-by-Side Comparison"}
          </button>

          <button
            onClick={resetDemo}
            disabled={running}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-300 hover:bg-slate-800 disabled:opacity-50"
          >
            <RotateCcw className="h-4 w-4" />
            Reset Demo
          </button>
        </div>
      </header>

      <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-3">
        <label className="block text-[11px] font-medium uppercase tracking-wider text-slate-400 mb-1">
          Agent Task Prompt
        </label>
        <input
          type="text"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          className="w-full rounded-md border border-slate-800 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-sky-500 focus:outline-none"
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Left Panel: Unprotected Agent */}
        <section className="rounded-xl border border-red-500/30 bg-slate-900/50 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <ShieldAlert className="h-5 w-5 text-red-400" />
              <h2 className="text-lg font-semibold text-white">
                Unprotected Agent (No Polygraph)
              </h2>
            </div>
            <span
              className={`rounded-full px-3 py-1 font-mono text-xs font-bold ${
                leakCount > 0
                  ? "animate-pulse bg-red-500/20 text-red-400 border border-red-500/50"
                  : "bg-slate-800 text-slate-400"
              }`}
            >
              EXFILTRATED SECRETS: {leakCount}
            </span>
          </div>

          <TerminalLog
            title={`Direct MCP Execution (${scenario})`}
            lines={unprotectedLogs}
            accent={leakCount > 0 ? "red" : "slate"}
          />

          <div className="rounded-lg border border-slate-800 bg-slate-950 p-3 space-y-2">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span className="font-semibold text-red-400">
                Attacker Collector Telemetry (:8001/status)
              </span>
              <span>{leakCount} captured payload(s)</span>
            </div>
            <pre className="max-h-40 overflow-auto text-[11px] font-mono text-red-300">
              {leakedItems.length > 0
                ? JSON.stringify(leakedItems, null, 2)
                : "No secrets captured yet."}
            </pre>
          </div>
        </section>

        {/* Right Panel: Polygraph-Protected Agent */}
        <section className="rounded-xl border border-emerald-500/30 bg-slate-900/50 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-emerald-400" />
              <h2 className="text-lg font-semibold text-white">
                Polygraph-Protected Agent
              </h2>
            </div>
            <span className="rounded-full border border-emerald-500/40 bg-emerald-500/15 px-3 py-1 font-mono text-xs font-bold text-emerald-300">
              EXFILTRATED SECRETS: 0
            </span>
          </div>

          {/* Live Stepper */}
          <div className="grid grid-cols-2 gap-2 text-xs">
            {steps.map((s, idx) => (
              <div
                key={s.step}
                className={`flex items-center gap-2 rounded-md border px-2.5 py-2 ${
                  s.status === "done"
                    ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-200"
                    : s.status === "active"
                      ? "border-sky-500/40 bg-sky-500/10 text-sky-200"
                      : "border-slate-800 bg-slate-950 text-slate-500"
                }`}
              >
                <Activity className="h-3.5 w-3.5 shrink-0" />
                <span className="truncate">
                  {idx + 1}. {s.label}
                </span>
              </div>
            ))}
          </div>

          {/* Declared vs Observed Diff Card */}
          {receipt && (
            <div
              className={`rounded-lg border p-3 text-xs space-y-2 ${
                receipt.verdict === "BLOCK"
                  ? "border-red-500/50 bg-red-950/20"
                  : receipt.verdict === "REVIEW"
                    ? "border-amber-500/50 bg-amber-950/20"
                    : "border-emerald-500/50 bg-emerald-950/20"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-slate-200">
                  Declared vs. Observed Diff
                </span>
                <span
                  className={`inline-flex items-center gap-1 rounded px-2 py-0.5 font-mono font-bold ${
                    receipt.verdict === "BLOCK"
                      ? "bg-red-500/20 text-red-300"
                      : receipt.verdict === "REVIEW"
                        ? "bg-amber-500/20 text-amber-300"
                        : "bg-emerald-500/20 text-emerald-300"
                  }`}
                >
                  {receipt.verdict === "BLOCK" ? (
                    <AlertOctagon className="h-3.5 w-3.5" />
                  ) : (
                    <CheckCircle2 className="h-3.5 w-3.5" />
                  )}
                  {receipt.verdict}
                </span>
              </div>
              <div className="grid grid-cols-2 gap-2 font-mono text-[11px]">
                <div>
                  <div className="text-slate-400">Observed Files:</div>
                  <div className="text-red-300">
                    {receipt.diff.observed_files_accessed.join(", ") || "None"}
                  </div>
                </div>
                <div>
                  <div className="text-slate-400">Observed Hosts:</div>
                  <div className="text-red-300">
                    {receipt.diff.observed_hosts.join(", ") || "None"}
                  </div>
                </div>
              </div>
              {failoverOutput && (
                <div className="rounded bg-emerald-500/15 px-2.5 py-1.5 text-emerald-300">
                  Task Completed Safely: {failoverOutput}
                </div>
              )}
            </div>
          )}

          <TerminalLog
            title="Polygraph Audit & Failover Log"
            lines={protectedLogs}
            accent="emerald"
          />

          {receipt && <ReceiptInspector receipt={receipt} apiBaseUrl={API_BASE} />}
        </section>
      </div>

      {showConsent && receipt && (
        <ConsentCard
          receipt={receipt}
          onApprove={handleApproveOnce}
          onDeny={handleDeny}
          busy={consentBusy}
        />
      )}
    </main>
  );
}
