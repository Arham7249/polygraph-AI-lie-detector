"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Check, Copy, KeyRound, Radio, RefreshCw, ShieldCheck } from "lucide-react";
import { ReceiptInspector, type AuditReceipt } from "@/components/ReceiptInspector";

interface PublicKeyInfo {
  algorithm: string;
  public_key_id: string;
  public_key_hex: string;
  public_key_pem: string;
}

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
  const [liveSync, setLiveSync] = useState(true);
  const [pubKeyInfo, setPubKeyInfo] = useState<PublicKeyInfo | null>(null);
  const [copiedPubKey, setCopiedPubKey] = useState(false);

  const fetchReceipts = useCallback(
    async (silent: boolean = false) => {
      if (!silent) setLoading(true);
      try {
        const resp = await fetch(`${apiBaseUrl}/api/receipts`);
        if (resp.ok) {
          const data = await resp.json();
          const list: AuditReceipt[] = data.receipts || [];
          setServerReceipts(list);
          setSelected((prev) => {
            if (!prev && list.length > 0) return list[0];
            if (!prev) return null;
            const updated = list.find((item) => item.audit_id === prev.audit_id);
            if (
              updated &&
              updated.signature?.payload_hash_sha256 !== prev.signature?.payload_hash_sha256
            ) {
              return updated;
            }
            return prev;
          });
        }
      } catch {
        // ignore if offline
      } finally {
        if (!silent) setLoading(false);
      }
    },
    [apiBaseUrl]
  );

  useEffect(() => {
    fetchReceipts(false);
    fetch(`${apiBaseUrl}/api/public-key`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data?.public_key_hex) setPubKeyInfo(data);
      })
      .catch(() => {
        // ignore if offline
      });
  }, [apiBaseUrl, fetchReceipts]);

  useEffect(() => {
    if (!liveSync) return;
    const timer = setInterval(() => {
      fetchReceipts(true);
    }, 3000);
    return () => clearInterval(timer);
  }, [liveSync, fetchReceipts]);

  const mergedById = new Map<string, AuditReceipt>();
  for (const r of [...serverReceipts, ...sessionReceipts]) {
    const existing = mergedById.get(r.audit_id);
    if (!existing) {
      mergedById.set(r.audit_id, r);
    } else if (
      r.consent_decision &&
      !existing.consent_decision
    ) {
      mergedById.set(r.audit_id, r);
    }
  }
  const receipts = Array.from(mergedById.values());

  const copyPubKeyHex = async () => {
    if (!pubKeyInfo) return;
    try {
      await navigator.clipboard.writeText(pubKeyInfo.public_key_hex);
      setCopiedPubKey(true);
      setTimeout(() => setCopiedPubKey(false), 1800);
    } catch {
      // ignore clipboard errors
    }
  };

  return (
    <div className="space-y-6">
      {pubKeyInfo && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-[20px] bg-[#00211D] px-6 py-4">
          <div className="flex flex-wrap items-center gap-3 text-xs">
            <KeyRound className="h-4 w-4 text-[#66CABE]" />
            <span className="font-semibold text-white">Ed25519 Trust Anchor</span>
            <span className="rounded-[6px] bg-[#001412] px-2.5 py-1 font-mono text-[11px] text-[#66CABE]">
              {pubKeyInfo.public_key_id}
            </span>
            <span className="font-mono text-[11px] text-[#99DBD4]">
              {pubKeyInfo.public_key_hex.slice(0, 16)}…{pubKeyInfo.public_key_hex.slice(-12)}
            </span>
          </div>
          <button
            type="button"
            onClick={copyPubKeyHex}
            className="inline-flex items-center gap-1.5 rounded-[6px] bg-[#004B49] px-3 py-1.5 text-xs font-medium text-white hover:bg-[#00A693] hover:text-[#001412] transition-colors"
          >
            {copiedPubKey ? (
              <>
                <Check className="h-3.5 w-3.5" />
                <span>Copied Public Key</span>
              </>
            ) : (
              <>
                <Copy className="h-3.5 w-3.5" />
                <span>Copy Public Key (Hex)</span>
              </>
            )}
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <section className="space-y-4 rounded-[24px] bg-[#00211D] p-7 lg:col-span-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-3">
              <ShieldCheck className="h-6 w-6 text-[#66CABE]" />
              <h2 className="text-[22px] font-semibold tracking-[-0.44px] text-white">
                Audit History
              </h2>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setLiveSync((v) => !v)}
                className={`inline-flex items-center gap-1.5 rounded-[6px] px-3 py-1.5 text-xs font-medium transition-colors ${
                  liveSync
                    ? "border border-[#00A693]/50 bg-[#00A693]/15 text-[#66CABE]"
                    : "bg-[#001412] text-[#99DBD4] hover:text-white"
                }`}
              >
                <Radio className={`h-3.5 w-3.5 ${liveSync ? "animate-pulse" : ""}`} />
                <span>{liveSync ? "Live Sync: ON" : "Live Sync: Paused"}</span>
              </button>
              <button
                type="button"
                onClick={() => fetchReceipts(false)}
                disabled={loading}
                className="inline-flex items-center gap-1.5 rounded-[6px] bg-[#004B49] px-3 py-1.5 text-xs font-medium text-[#99DBD4] hover:text-white"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
                Refresh
              </button>
            </div>
          </div>

          {receipts.length === 0 ? (
            <div className="rounded-[16px] bg-[#001412] p-6 text-center text-xs text-[#99DBD4]">
              No receipts yet. Run an audit in{" "}
              <span className="font-semibold text-white">Connect &amp; Audit</span> or from a{" "}
              <span className="font-semibold text-white">connected AI agent</span>.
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
                    type="button"
                    onClick={() => setSelected(r)}
                    className={`w-full rounded-[16px] bg-[#001412] p-4 text-left transition-all ${
                      isSelected ? "ring-1 ring-[#00A693]" : "hover:ring-1 hover:ring-[#004B49]"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-sm font-semibold text-white">
                          {r.tool.tool_id}
                        </span>
                        <span className="rounded bg-[#00211D] px-1.5 py-0.5 font-mono text-[10px] text-[#99DBD4]">
                          {r.tool.source}
                        </span>
                      </div>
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
    </div>
  );
}
