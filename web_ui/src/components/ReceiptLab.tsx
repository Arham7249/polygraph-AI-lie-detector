"use client";

import React, { useEffect, useState } from "react";
import { RefreshCw, ShieldCheck } from "lucide-react";
import { ReceiptInspector, type AuditReceipt } from "@/components/ReceiptInspector";

interface ReceiptLabProps {
  apiBaseUrl: string;
  sessionReceipts: AuditReceipt[];
}

export function ReceiptLab({ apiBaseUrl, sessionReceipts }: ReceiptLabProps) {
  const [serverReceipts, setServerReceipts] = useState<AuditReceipt[]>([]);
  const [selected, setSelected] = useState<AuditReceipt | null>(
    sessionReceipts[0] || null
  );
  const [loading, setLoading] = useState(false);

  const fetchReceipts = async () => {
    setLoading(true);
    try {
      const resp = await fetch(`${apiBaseUrl}/api/receipts`);
      if (resp.ok) {
        const data = await resp.json();
        const list: AuditReceipt[] = data.receipts || [];
        setServerReceipts(list);
        if (!selected && list.length > 0) {
          setSelected(list[0]);
        }
      }
    } catch {
      // ignore if offline
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReceipts();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [apiBaseUrl]);

  const mergedById = new Map<string, AuditReceipt>();
  for (const r of [...sessionReceipts, ...serverReceipts]) {
    if (!mergedById.has(r.audit_id)) {
      mergedById.set(r.audit_id, r);
    }
  }
  const receipts = Array.from(mergedById.values());

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      <section className="space-y-4 rounded-[24px] bg-[#00211D] p-7 lg:col-span-5">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-3">
            <ShieldCheck className="h-6 w-6 text-[#66CABE]" />
            <h2 className="text-[22px] font-semibold tracking-[-0.44px] text-white">
              Session Audit History
            </h2>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={fetchReceipts}
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-[6px] bg-[#004B49] px-3 py-1.5 text-xs font-medium text-[#99DBD4] hover:text-white"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </button>
            <span className="text-[14px] font-medium text-[#66CABE]">01</span>
          </div>
        </div>

        {receipts.length === 0 ? (
          <div className="rounded-[16px] bg-[#001412] p-6 text-center text-xs text-[#99DBD4]">
            No receipts yet. Run an audit in{" "}
            <span className="font-semibold text-white">Audit &amp; Connect</span> or{" "}
            <span className="font-semibold text-white">Demo Arena</span>.
          </div>
        ) : (
          <div className="max-h-[420px] space-y-2.5 overflow-y-auto pr-1">
            {receipts.map((r) => {
              const isSelected = selected?.audit_id === r.audit_id;
              const verdictColor =
                r.verdict === "BLOCK"
                  ? "border-red-500/40 bg-red-950/60 text-red-300"
                  : r.verdict === "REVIEW"
                    ? "border-amber-500/40 bg-amber-950/60 text-amber-300"
                    : "border-[#00A693]/40 bg-[#00A693]/15 text-[#66CABE]";
              return (
                <button
                  key={r.audit_id}
                  onClick={() => setSelected(r)}
                  className={`w-full rounded-[16px] bg-[#001412] p-4 text-left transition-all ${
                    isSelected ? "ring-1 ring-[#00A693]" : "hover:ring-1 hover:ring-[#004B49]"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-sm font-semibold text-white">
                      {r.tool.tool_id}
                    </span>
                    <span
                      className={`rounded-[4px] border px-2 py-0.5 font-mono text-[10px] font-bold ${verdictColor}`}
                    >
                      {r.verdict}
                    </span>
                  </div>
                  <div className="mt-1.5 flex items-center justify-between font-mono text-[11px] text-[#99DBD4]">
                    <span>{r.audit_id}</span>
                    <span>
                      {r.sandbox.provider} · {r.timestamp_utc}
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        )}
      </section>

      <section className="space-y-4 lg:col-span-7">
        {selected ? (
          <>
            <div className="rounded-[24px] bg-[#00211D] px-5 py-4 text-xs text-[#99DBD4]">
              Click <span className="font-semibold text-white">Edit JSON (Test Tamper)</span>{" "}
              below, change any field (e.g.{" "}
              <code className="rounded bg-[#001412] px-1.5 py-0.5 font-mono text-[#66CABE]">
                &quot;verdict&quot;: &quot;PASS&quot;
              </code>
              ), and click{" "}
              <span className="font-semibold text-[#66CABE]">Verify Signature</span> to watch
              Ed25519 tamper detection reject it.
            </div>
            <ReceiptInspector
              receipt={selected}
              apiBaseUrl={apiBaseUrl}
              allowTamperLab={true}
            />
          </>
        ) : (
          <div className="rounded-[24px] bg-[#00211D] p-10 text-center text-sm text-[#99DBD4]">
            Select an Audit Receipt from the history list to inspect and tamper-test its Ed25519
            signature.
          </div>
        )}
      </section>
    </div>
  );
}
