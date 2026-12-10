"use client";

import React, { useEffect, useState } from "react";
import { Check, CheckCircle2, Copy, FileCheck2, Pencil, RotateCcw, ShieldAlert } from "lucide-react";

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
  allowTamperLab?: boolean;
}

export function ReceiptInspector({
  receipt,
  apiBaseUrl,
  allowTamperLab = false,
}: ReceiptInspectorProps) {
  const [verified, setVerified] = useState<boolean | null>(null);
  const [verifying, setVerifying] = useState(false);
  const [copied, setCopied] = useState(false);
  const [editMode, setEditMode] = useState(false);
  const [rawJson, setRawJson] = useState(() => JSON.stringify(receipt, null, 2));
  const [parseError, setParseError] = useState<string | null>(null);

  const sigHash = receipt.signature?.payload_hash_sha256 ?? "";
  useEffect(() => {
    setRawJson(JSON.stringify(receipt, null, 2));
    setVerified(null);
    setParseError(null);
    setEditMode(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [receipt.audit_id, sigHash]);

  const handleVerify = async () => {
    setVerifying(true);
    setParseError(null);
    try {
      const payloadToVerify = editMode ? JSON.parse(rawJson) : receipt;
      const resp = await fetch(`${apiBaseUrl}/api/receipt/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ receipt: payloadToVerify }),
      });
      const data = await resp.json();
      setVerified(Boolean(data.valid));
    } catch (err) {
      setParseError(err instanceof Error ? err.message : "Invalid JSON");
      setVerified(false);
    } finally {
      setVerifying(false);
    }
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(editMode ? rawJson : JSON.stringify(receipt, null, 2));
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // ignore clipboard errors
    }
  };

  return (
    <div className="rounded-[24px] bg-[#00211D] p-6 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5 text-sm font-semibold text-white">
          <FileCheck2 className="h-4 w-4 text-[#66CABE]" />
          <span>Signed JSON Audit Receipt</span>
          <span className="rounded-[6px] bg-[#001412] px-2.5 py-1 font-mono text-[11px] font-medium text-[#99DBD4]">
            {receipt.audit_id}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {allowTamperLab && (
            <button
              onClick={() => {
                if (editMode) {
                  setRawJson(JSON.stringify(receipt, null, 2));
                }
                setEditMode((v) => !v);
                setVerified(null);
                setParseError(null);
              }}
              className={`inline-flex items-center gap-1.5 rounded-[6px] px-3 py-1.5 text-xs font-medium transition-colors ${
                editMode
                  ? "border border-amber-500/40 bg-amber-950/60 text-amber-300"
                  : "bg-[#004B49] text-[#99DBD4] hover:text-white"
              }`}
            >
              {editMode ? <RotateCcw className="h-3.5 w-3.5" /> : <Pencil className="h-3.5 w-3.5" />}
              <span>{editMode ? "Reset JSON" : "Edit JSON (Test Tamper)"}</span>
            </button>
          )}

          <button
            onClick={handleCopy}
            className="inline-flex items-center gap-1.5 rounded-[6px] bg-[#004B49] px-3 py-1.5 text-xs font-medium text-[#99DBD4] hover:text-white"
          >
            {copied ? (
              <Check className="h-3.5 w-3.5 text-[#00A693]" />
            ) : (
              <Copy className="h-3.5 w-3.5" />
            )}
            <span>{copied ? "Copied" : "Copy"}</span>
          </button>

          <button
            onClick={handleVerify}
            disabled={verifying}
            className="inline-flex items-center gap-1.5 rounded-[6px] bg-[#00A693] px-3.5 py-1.5 text-xs font-semibold text-[#001412] hover:bg-[#66CABE] disabled:opacity-50"
          >
            {verified === true ? (
              <>
                <CheckCircle2 className="h-3.5 w-3.5" />
                <span>Ed25519 Signature Valid</span>
              </>
            ) : verified === false ? (
              <>
                <ShieldAlert className="h-3.5 w-3.5 text-red-900" />
                <span className="text-red-950">Signature Invalid</span>
              </>
            ) : (
              <span>{verifying ? "Verifying..." : "Verify Signature"}</span>
            )}
          </button>
        </div>
      </div>

      {parseError && (
        <div className="rounded-[12px] border border-red-500/40 bg-red-950/60 px-3 py-2 font-mono text-xs text-red-300">
          JSON parse error: {parseError}
        </div>
      )}

      {editMode ? (
        <textarea
          value={rawJson}
          onChange={(e) => {
            setRawJson(e.target.value);
            setVerified(null);
            setParseError(null);
          }}
          rows={12}
          className="w-full rounded-[16px] border border-[#00A693] bg-[#001412] p-4 font-mono text-[11px] leading-relaxed text-white focus:outline-none"
        />
      ) : (
        <pre className="max-h-60 overflow-auto rounded-[16px] bg-[#001412] p-4 font-mono text-[11px] leading-relaxed text-[#99DBD4]">
          {JSON.stringify(receipt, null, 2)}
        </pre>
      )}
    </div>
  );
}
