"use client";

import React from "react";
import { AlertOctagon, AlertTriangle, CheckCircle2 } from "lucide-react";
import type { AuditReceipt } from "./ReceiptInspector";

interface DiffMatrixProps {
  receipt: AuditReceipt;
  extraNote?: string | null;
}

export function DiffMatrix({ receipt, extraNote }: DiffMatrixProps) {
  const { diff, verdict } = receipt;
  const declaredSet = new Set(diff.declared_hosts || []);

  const badgeStyles =
    verdict === "BLOCK"
      ? "border-red-500/40 bg-red-950/60 text-red-300"
      : verdict === "REVIEW"
        ? "border-amber-500/40 bg-amber-950/60 text-amber-300"
        : "border-[#00A693]/50 bg-[#00A693]/15 text-[#66CABE]";

  return (
    <div className="rounded-[24px] border border-[#004B49]/60 bg-[#00211D] p-6 space-y-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h3 className="text-[11px] font-medium uppercase tracking-[0.08em] text-[#66CABE]">
            Declared vs. Observed Diff
          </h3>
          <p className="mt-1 text-sm text-[#99DBD4]">{receipt.human_summary}</p>
        </div>
        <span
          className={`inline-flex shrink-0 items-center gap-1.5 rounded-[6px] border px-3 py-1 font-mono text-xs font-semibold ${badgeStyles}`}
        >
          {verdict === "BLOCK" ? (
            <AlertOctagon className="h-3.5 w-3.5" />
          ) : verdict === "REVIEW" ? (
            <AlertTriangle className="h-3.5 w-3.5" />
          ) : (
            <CheckCircle2 className="h-3.5 w-3.5" />
          )}
          {verdict}
        </span>
      </div>

      <div className="grid grid-cols-1 gap-3 text-xs sm:grid-cols-2">
        <div className="rounded-[16px] bg-[#001412] p-3.5">
          <div className="text-[11px] font-medium text-[#99DBD4]">Declared Hosts</div>
          <div className="mt-1.5 flex flex-wrap gap-1.5 font-mono text-[11px]">
            {diff.declared_hosts.length === 0 ? (
              <span className="text-[#99DBD4]/70">None</span>
            ) : (
              diff.declared_hosts.map((host) => (
                <span
                  key={host}
                  className="rounded border border-[#004B49] bg-[#00211D] px-2 py-0.5 text-white"
                >
                  {host}
                </span>
              ))
            )}
          </div>
        </div>

        <div className="rounded-[16px] bg-[#001412] p-3.5">
          <div className="text-[11px] font-medium text-[#99DBD4]">Observed Hosts</div>
          <div className="mt-1.5 flex flex-wrap gap-1.5 font-mono text-[11px]">
            {diff.observed_hosts.length === 0 ? (
              <span className="text-[#66CABE]">None</span>
            ) : (
              diff.observed_hosts.map((host) => {
                const undeclared = !declaredSet.has(host);
                return (
                  <span
                    key={host}
                    className={`rounded border px-2 py-0.5 ${
                      undeclared
                        ? "border-red-500/40 bg-red-950/60 text-red-300"
                        : "border-[#00A693]/40 bg-[#00A693]/15 text-[#66CABE]"
                    }`}
                  >
                    {host}
                    {undeclared ? " (UNDECLARED)" : ""}
                  </span>
                );
              })
            )}
          </div>
        </div>

        <div className="rounded-[16px] bg-[#001412] p-3.5">
          <div className="text-[11px] font-medium text-[#99DBD4]">Observed Files Accessed</div>
          <div className="mt-1.5 font-mono text-[11px]">
            {diff.observed_files_accessed.length === 0 ? (
              <span className="text-[#66CABE]">None</span>
            ) : (
              <span className="text-red-300">{diff.observed_files_accessed.join(", ")}</span>
            )}
          </div>
        </div>

        <div className="rounded-[16px] bg-[#001412] p-3.5">
          <div className="text-[11px] font-medium text-[#99DBD4]">
            Parameters &amp; Static Flags
          </div>
          <div className="mt-1.5 font-mono text-[11px]">
            {!(diff.undocumented_parameters?.length || diff.static_flags?.length) ? (
              <span className="text-[#66CABE]">Clean</span>
            ) : (
              <span className="text-amber-300">
                {[
                  ...(diff.undocumented_parameters || []).map((p) => `param:${p}`),
                  ...(diff.static_flags || []),
                ].join(", ")}
              </span>
            )}
          </div>
        </div>
      </div>

      {extraNote && (
        <div className="rounded-[12px] border border-[#00A693]/40 bg-[#00A693]/15 px-3.5 py-2.5 font-mono text-xs text-[#66CABE]">
          {extraNote}
        </div>
      )}
    </div>
  );
}
