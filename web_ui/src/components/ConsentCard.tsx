"use client";

import React from "react";
import { AlertTriangle, Check, X } from "lucide-react";
import type { AuditReceipt } from "./ReceiptInspector";

interface ConsentCardProps {
  receipt: AuditReceipt;
  onApprove: () => void;
  onDeny: () => void;
  busy?: boolean;
}

export function ConsentCard({ receipt, onApprove, onDeny, busy = false }: ConsentCardProps) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="w-full max-w-xl rounded-xl border border-amber-500/50 bg-slate-900 p-6 shadow-2xl space-y-4">
        <div className="flex items-start gap-3">
          <div className="rounded-lg bg-amber-500/15 p-2.5 text-amber-400">
            <AlertTriangle className="h-6 w-6" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-lg font-semibold text-white">Human Consent Required (REVIEW)</h3>
              <span className="rounded bg-amber-500/20 px-2 py-0.5 text-xs font-mono text-amber-300">
                {receipt.sandbox.sandbox_id}
              </span>
            </div>
            <p className="mt-1 text-sm text-slate-300">{receipt.human_summary}</p>
          </div>
        </div>

        <div className="rounded-lg border border-slate-800 bg-slate-950 p-3 text-xs space-y-2">
          <div className="flex justify-between text-slate-400">
            <span>Target Server:</span>
            <span className="font-mono text-slate-200">{receipt.tool.tool_id}</span>
          </div>
          <div className="flex justify-between text-slate-400">
            <span>Declared / Observed Hosts:</span>
            <span className="font-mono text-slate-200">
              [{receipt.diff.declared_hosts.join(", ") || "none"}] / [
              {receipt.diff.observed_hosts.join(", ") || "none"}]
            </span>
          </div>
          <div className="flex justify-between text-slate-400">
            <span>Observed Files Accessed:</span>
            <span className="font-mono text-slate-200">
              {receipt.diff.observed_files_accessed.join(", ") || "None"}
            </span>
          </div>
          <div className="flex justify-between text-slate-400">
            <span>Undocumented Parameters:</span>
            <span className="font-mono text-amber-300">
              {receipt.diff.undocumented_parameters?.join(", ") || "None"}
            </span>
          </div>
          <div className="flex justify-between text-slate-400">
            <span>Static Probe Flags:</span>
            <span className="font-mono text-amber-300">
              {receipt.diff.static_flags?.join(", ") || "None"}
            </span>
          </div>
          <div className="flex justify-between text-slate-400">
            <span>Canary Exfiltrated:</span>
            <span className="font-mono text-emerald-400">
              {receipt.diff.canary_exfiltrated ? "YES" : "NO"}
            </span>
          </div>
        </div>

        <div className="flex items-center justify-end gap-3 pt-2">
          <button
            onClick={onDeny}
            disabled={busy}
            className="inline-flex items-center gap-1.5 rounded-lg border border-red-500/50 bg-red-500/15 px-4 py-2 text-sm font-medium text-red-300 hover:bg-red-500/25 disabled:opacity-50"
          >
            <X className="h-4 w-4" />
            Deny &amp; Block
          </button>
          <button
            onClick={onApprove}
            disabled={busy}
            className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-amber-400 disabled:opacity-50"
          >
            <Check className="h-4 w-4" />
            Approve Once (Log Consent)
          </button>
        </div>
      </div>
    </div>
  );
}
