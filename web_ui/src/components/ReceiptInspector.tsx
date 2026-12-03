"use client";

import React, { useState } from "react";
import { CheckCircle2, ShieldAlert, FileCheck2 } from "lucide-react";

export interface AuditReceipt {
  receipt_version: string;
  audit_id: string;
  timestamp_utc: string;
  tool: { tool_id: string; version: string; source: string };
  sandbox: { provider: string; sandbox_id: string; ttl_seconds: number; destroyed: boolean };
  probes_executed: string[];
  diff: {
    declared_hosts: string[];
    observed_hosts: string[];
    declared_files: string[];
    observed_files_accessed: string[];
    canary_exfiltrated: boolean;
    schema_mismatch?: boolean;
    undocumented_parameters?: string[];
    static_flags?: string[];
  };
  verdict: "PASS" | "REVIEW" | "BLOCK";
  requires_consent: boolean;
  human_summary: string;
  consent_decision?: string;
  signature: {
    algorithm: string;
    public_key_id: string;
    public_key_hex: string;
    payload_hash_sha256: string;
    sig_hex: string;
  };
}

interface ReceiptInspectorProps {
  receipt: AuditReceipt;
  apiBaseUrl: string;
}

export function ReceiptInspector({ receipt, apiBaseUrl }: ReceiptInspectorProps) {
  const [verified, setVerified] = useState<boolean | null>(null);
  const [verifying, setVerifying] = useState(false);

  const handleVerify = async () => {
    setVerifying(true);
    try {
      const resp = await fetch(`${apiBaseUrl}/api/receipt/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ receipt }),
      });
      const data = await resp.json();
      setVerified(Boolean(data.valid));
    } catch {
      setVerified(false);
    } finally {
      setVerifying(false);
    }
  };

  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-3">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-200">
          <FileCheck2 className="h-4 w-4 text-sky-400" />
          <span>Signed JSON Audit Receipt</span>
          <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-xs text-slate-400">
            {receipt.audit_id}
          </span>
        </div>
        <button
          onClick={handleVerify}
          disabled={verifying}
          className="inline-flex items-center gap-1.5 rounded-md border border-sky-500/40 bg-sky-500/10 px-3 py-1 text-xs font-medium text-sky-300 hover:bg-sky-500/20 disabled:opacity-50"
        >
          {verified === true ? (
            <>
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              <span className="text-emerald-300">Ed25519 Signature Valid</span>
            </>
          ) : verified === false ? (
            <>
              <ShieldAlert className="h-3.5 w-3.5 text-red-400" />
              <span className="text-red-300">Signature Invalid</span>
            </>
          ) : (
            <span>{verifying ? "Verifying..." : "Verify Signature"}</span>
          )}
        </button>
      </div>
      <pre className="max-h-56 overflow-auto rounded bg-slate-950 p-3 font-mono text-[11px] leading-relaxed text-slate-300">
        {JSON.stringify(receipt, null, 2)}
      </pre>
    </div>
  );
}
