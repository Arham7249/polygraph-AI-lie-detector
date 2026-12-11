"use client";

import { useEffect } from "react";
import { Icon } from "@/components/design/icons";
import type { AuditReceipt } from "@/lib/api";

interface ConsentGateProps {
  receipt: AuditReceipt;
  busy: boolean;
  onApprove: () => void;
  onDeny: () => void;
}

export function ConsentGate({ receipt, busy, onApprove, onDeny }: ConsentGateProps) {
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !busy) onDeny();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [busy, onDeny]);

  const rows: { label: string; value: string; warn?: boolean }[] = [
    { label: "Target server", value: receipt.tool.tool_id },
    {
      label: "Declared hosts",
      value: receipt.diff.declared_hosts.join(", ") || "none",
    },
    {
      label: "Observed hosts",
      value: receipt.diff.observed_hosts.join(", ") || "none",
      warn: receipt.diff.observed_hosts.some(
        (host) => !receipt.diff.declared_hosts.includes(host)
      ),
    },
    {
      label: "Files accessed",
      value: receipt.diff.observed_files_accessed.join(", ") || "none",
      warn: receipt.diff.observed_files_accessed.length > 0,
    },
    {
      label: "Undocumented parameters",
      value: receipt.diff.undocumented_parameters?.join(", ") || "none",
      warn: Boolean(receipt.diff.undocumented_parameters?.length),
    },
    {
      label: "Static flags",
      value: receipt.diff.static_flags?.join(", ") || "none",
      warn: Boolean(receipt.diff.static_flags?.length),
    },
    {
      label: "Canary exfiltration",
      value: receipt.diff.canary_exfiltrated ? "YES" : "no",
      warn: receipt.diff.canary_exfiltrated,
    },
  ];

  return (
    <div className="consent-overlay" role="dialog" aria-modal="true">
      <div className="consent-dialog">
        <h3>
          Human consent required <em>REVIEW</em>
        </h3>
        <p>{receipt.human_summary}</p>
        <div className="consent-grid">
          {rows.map((row) => (
            <div key={row.label} className={row.warn ? "warn" : undefined}>
              <span>{row.label}</span>
              <b>{row.value}</b>
            </div>
          ))}
        </div>
        <div className="consent-actions">
          <button type="button" className="deny" onClick={onDeny} disabled={busy}>
            <Icon name="x" /> Deny &amp; block
          </button>
          <button type="button" className="approve" onClick={onApprove} disabled={busy}>
            <Icon name="check" /> Approve once (log consent)
          </button>
        </div>
      </div>
    </div>
  );
}
