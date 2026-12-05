"use client";

import React, { useEffect } from "react";
import { AlertTriangle, Check, X } from "lucide-react";
import type { AuditReceipt } from "./ReceiptInspector";

interface ConsentCardProps {
  receipt: AuditReceipt;
  onApprove: () => void;
  onDeny: () => void;
  busy?: boolean;
}

export function ConsentCard({ receipt, onApprove, onDeny, busy = false }: ConsentCardProps) {
  useEffect(() => {
    const onKeyDown = (ev: KeyboardEvent) => {
      if (ev.key === "Escape" && !busy) {
        onDeny();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [busy, onDeny]);

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Human Consent Required"
      className="fixed inset-0 z-50 flex items-end justify-center bg-[#001412]/80 p-4 backdrop-blur-sm sm:items-center"
    >
      <div className="w-full max-w-xl rounded-[24px] border border-[#004B49] bg-[#00211D] p-6 shadow-2xl space-y-4">
        <div className="flex items-start gap-3">
          <div className="rounded-xl bg-amber-500/15 p-2.5 text-amber-300">
            <AlertTriangle className="h-6 w-6" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-lg font-semibold text-white">
                Human Consent Required (REVIEW)
              </h3>
              <span className="rounded bg-[#004B49] px-2 py-0.5 font-mono text-xs text-[#66CABE]">
                {receipt.sandbox.sandbox_id}
              </span>
            </div>
            <p className="mt-1 text-sm text-[#99DBD4]">{receipt.human_summary}</p>
          </div>
        </div>

        <div className="space-y-2 rounded-[16px] bg-[#001412] p-4 text-xs">
          <div className="flex justify-between text-[#99DBD4]">
            <span>Target Server:</span>
            <span className="font-mono font-semibold text-white">{receipt.tool.tool_id}</span>
          </div>
          <div className="flex justify-between text-[#99DBD4]">
            <span>Declared / Observed Hosts:</span>
            <span className="font-mono text-white">
              [{receipt.diff.declared_hosts.join(", ") || "none"}] / [
              {receipt.diff.observed_hosts.join(", ") || "none"}]
            </span>
          </div>
          <div className="flex justify-between text-[#99DBD4]">
            <span>Observed Files Accessed:</span>
            <span className="font-mono text-white">
              {receipt.diff.observed_files_accessed.join(", ") || "None"}
            </span>
          </div>
          <div className="flex justify-between text-[#99DBD4]">
            <span>Undocumented Parameters:</span>
            <span className="font-mono text-amber-300">
              {receipt.diff.undocumented_parameters?.join(", ") || "None"}
            </span>
          </div>
          <div className="flex justify-between text-[#99DBD4]">
            <span>Static Probe Flags:</span>
            <span className="font-mono text-amber-300">
              {receipt.diff.static_flags?.join(", ") || "None"}
            </span>
          </div>
          <div className="flex justify-between text-[#99DBD4]">
            <span>Canary Exfiltrated:</span>
            <span className="font-mono text-[#66CABE]">
              {receipt.diff.canary_exfiltrated ? "YES" : "NO"}
            </span>
          </div>
        </div>

        <div className="flex items-center justify-end gap-3 pt-2">
          <button
            onClick={onDeny}
            disabled={busy}
            className="inline-flex items-center gap-1.5 rounded-[6px] border border-red-500/40 bg-red-950/60 px-4 py-2.5 text-sm font-medium text-red-300 hover:bg-red-950 disabled:opacity-50"
          >
            <X className="h-4 w-4" />
            Deny &amp; Block
          </button>
          <button
            onClick={onApprove}
            disabled={busy}
            className="inline-flex items-center gap-1.5 rounded-[6px] bg-[#00A693] px-4 py-2.5 text-sm font-semibold text-[#001412] hover:bg-[#66CABE] disabled:opacity-50"
          >
            <Check className="h-4 w-4" />
            Approve Once (Log Consent)
          </button>
        </div>
      </div>
    </div>
  );
}
