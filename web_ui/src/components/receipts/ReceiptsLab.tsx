"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Icon } from "@/components/design/icons";
import { DiffPanel } from "@/components/evidence/DiffPanel";
import { ReceiptInspectorPanel } from "@/components/evidence/ReceiptInspectorPanel";
import { showToast } from "@/components/Toast";
import {
  copyToClipboard,
  displayId,
  type AuditReceipt,
  type PublicKeyInfo,
} from "@/lib/api";

type Filter = "all" | "pass" | "review" | "block";

const FILTER_LABEL: Record<Filter, string> = {
  all: "all",
  pass: "verified",
  review: "review",
  block: "blocked",
};

function verdictClass(verdict: AuditReceipt["verdict"]): string {
  if (verdict === "BLOCK") return "blocked";
  if (verdict === "REVIEW") return "review";
  return "safe";
}

/** Cheap identity of the fields the ledger renders, used to skip no-op polls. */
function fingerprint(receipts: AuditReceipt[]): string {
  return receipts
    .map(
      (receipt) =>
        `${receipt.audit_id}:${receipt.verdict}:${receipt.consent_decision ?? ""}:${
          receipt.signature?.payload_hash_sha256 ?? ""
        }`
    )
    .join("|");
}

function relativeTime(timestamp: string): string {
  const then = Date.parse(timestamp);
  if (Number.isNaN(then)) return timestamp;
  const seconds = Math.max(Math.round((Date.now() - then) / 1000), 0);
  if (seconds < 60) return "just now";
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} h ago`;
  return `${Math.round(hours / 24)} d ago`;
}

export function ReceiptsLab({
  apiBaseUrl,
  sessionReceipts,
}: {
  apiBaseUrl: string;
  sessionReceipts: AuditReceipt[];
}) {
  const [serverReceipts, setServerReceipts] = useState<AuditReceipt[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(
    sessionReceipts[0]?.audit_id ?? null
  );
  const [filter, setFilter] = useState<Filter>("all");
  const [liveSync, setLiveSync] = useState(true);
  const [loading, setLoading] = useState(false);
  const [pubKey, setPubKey] = useState<PublicKeyInfo | null>(null);

  const fetchReceipts = useCallback(
    async (silent = false) => {
      if (!silent) setLoading(true);
      try {
        const response = await fetch(`${apiBaseUrl}/api/receipts`);
        if (response.ok) {
          const data = await response.json();
          const next = (data.receipts ?? []) as AuditReceipt[];
          // Polling every 3s must not re-render (and repaint) the whole lab
          // when nothing changed: compare the fields we actually display.
          setServerReceipts((previous) =>
            fingerprint(previous) === fingerprint(next) ? previous : next
          );
        }
      } catch {
        // offline: keep whatever is already loaded
      } finally {
        if (!silent) setLoading(false);
      }
    },
    [apiBaseUrl]
  );

  const pollReceipts = useCallback(() => {
    // Background tabs do not need fresh receipts.
    if (document.hidden) return;
    fetchReceipts(true);
  }, [fetchReceipts]);

  useEffect(() => {
    fetchReceipts(false);
    fetch(`${apiBaseUrl}/api/public-key`)
      .then((response) => (response.ok ? response.json() : null))
      .then((data) => {
        if (data?.public_key_hex) setPubKey(data as PublicKeyInfo);
      })
      .catch(() => {
        // offline: trust anchor chip is simply hidden
      });
  }, [apiBaseUrl, fetchReceipts]);

  useEffect(() => {
    if (!liveSync) return;
    const timer = setInterval(pollReceipts, 3000);
    return () => clearInterval(timer);
  }, [liveSync, pollReceipts]);

  const receipts = useMemo(() => {
    const merged = new Map<string, AuditReceipt>();
    for (const receipt of [...sessionReceipts, ...serverReceipts]) {
      const existing = merged.get(receipt.audit_id);
      if (!existing) {
        merged.set(receipt.audit_id, receipt);
      } else if (receipt.consent_decision && !existing.consent_decision) {
        merged.set(receipt.audit_id, receipt);
      }
    }
    return Array.from(merged.values()).sort(
      (a, b) => Date.parse(b.timestamp_utc) - Date.parse(a.timestamp_utc)
    );
  }, [serverReceipts, sessionReceipts]);

  useEffect(() => {
    if (selectedId && receipts.some((receipt) => receipt.audit_id === selectedId)) {
      return;
    }
    setSelectedId(receipts[0]?.audit_id ?? null);
  }, [receipts, selectedId]);

  const visible = receipts.filter(
    (receipt) => filter === "all" || receipt.verdict === filter.toUpperCase()
  );
  const selected =
    receipts.find((receipt) => receipt.audit_id === selectedId) ?? receipts[0] ?? null;

  const stats = useMemo(() => {
    const pass = receipts.filter((receipt) => receipt.verdict === "PASS").length;
    const risky = receipts.filter((receipt) => receipt.verdict !== "PASS").length;
    const signed = receipts.filter((receipt) => receipt.signature?.sig_hex).length;
    return {
      total: receipts.length,
      pass,
      risky,
      signedPct: receipts.length ? Math.round((signed / receipts.length) * 100) : 100,
    };
  }, [receipts]);

  const copy = async (text: string, label: string) => {
    if (await copyToClipboard(text)) showToast(`${label} copied`);
  };

  return (
    <div className="receipt-page">
      <section className="lab-hero shell">
        <div className="lab-hero-copy">
          <div className="lab-kicker">
            <span>
              <i /> CANARYEYE EVIDENCE
            </span>
            <b />
            <small>FORENSIC LAB</small>
          </div>
          <h1>
            Proof,
            <br />
            <em>not promises.</em>
          </h1>
          <p>
            A forensic workspace for every server you test. Verify signatures,
            compare behavior, and make every connection defensible.
          </p>
        </div>
      </section>

      <section className="lab-stats shell">
        <article>
          <span>Receipts in ledger</span>
          <strong>{stats.total}</strong>
          <small>{loading ? "syncing…" : "Ed25519 signed"}</small>
        </article>
        <article>
          <span>Safe to connect</span>
          <strong>{stats.pass}</strong>
          <small>
            {stats.total ? Math.round((stats.pass / stats.total) * 100) : 0}% pass rate
          </small>
        </article>
        <article>
          <span>Blocked &amp; review</span>
          <strong>{stats.risky}</strong>
          <small className="alert-copy">Requires action or consent</small>
        </article>
        <article>
          <span>Signed receipts</span>
          <strong>{stats.signedPct}%</strong>
          <small>{pubKey ? pubKey.public_key_id : "trust anchor loading"}</small>
        </article>
      </section>

      <section className="lab-workspace shell">
        <div className="lab-toolbar">
          <div>
            <span className="archive-kicker">
              <i /> EVIDENCE LEDGER
            </span>
            <h2>Recent audit receipts</h2>
          </div>
          <div className="lab-toolbar-actions">
            <span className={liveSync ? "detail-sync" : "detail-sync paused"}>
              <i /> {liveSync ? "LIVE SYNC" : "PAUSED"}
              <button type="button" onClick={() => setLiveSync((value) => !value)}>
                {liveSync ? "STOP" : "START"}
              </button>
            </span>
            <div className="filter-tabs">
              {(Object.keys(FILTER_LABEL) as Filter[]).map((value) => (
                <button
                  type="button"
                  className={filter === value ? "selected" : ""}
                  key={value}
                  onClick={() => setFilter(value)}
                >
                  {FILTER_LABEL[value]}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="lab-layout">
          <div className="receipt-list">
            <div className="receipt-list-head">
              <span>Target</span>
              <span>Verdict</span>
              <span>Probes</span>
              <span>Audited</span>
            </div>

            {visible.length === 0 ? (
              <div className="lab-empty">
                No receipts match this filter yet.
                <br />
                Run an audit from{" "}
                <Link href="/#audit">Connect &amp; Audit</Link> or from a connected
                agent, then watch it appear here.
              </div>
            ) : (
              visible.map((receipt) => (
                <button
                  type="button"
                  className={
                    selected?.audit_id === receipt.audit_id
                      ? "receipt-row selected"
                      : "receipt-row"
                  }
                  key={receipt.audit_id}
                  onClick={() => setSelectedId(receipt.audit_id)}
                >
                  <span className="target-cell">
                    <i className={verdictClass(receipt.verdict)} />
                    <span>
                      <strong>{receipt.tool.tool_id}</strong>
                      <small>
                        {displayId(receipt.audit_id)} · v{receipt.tool.version}
                      </small>
                    </span>
                  </span>
                  <span className={`verdict-badge ${verdictClass(receipt.verdict)}`}>
                    {receipt.verdict === "PASS"
                      ? "Verified"
                      : receipt.verdict === "BLOCK"
                        ? "Blocked"
                        : "Review"}
                  </span>
                  <span className="mono-cell">
                    {receipt.probes_executed.length}
                  </span>
                  <span className="time-cell">
                    {relativeTime(receipt.timestamp_utc)}
                    <Icon name="arrow" size={15} />
                  </span>
                </button>
              ))
            )}
          </div>

          {selected ? (
            <aside className={`receipt-detail ${verdictClass(selected.verdict)}`}>
              <div className="detail-watermark">
                <Icon name={selected.verdict === "BLOCK" ? "x" : "check"} size={130} />
              </div>
              <div className="detail-top">
                <span>RECEIPT / {displayId(selected.audit_id)}</span>
                <span className={`verdict-badge ${verdictClass(selected.verdict)}`}>
                  {selected.verdict === "PASS"
                    ? "VERIFIED"
                    : selected.verdict === "BLOCK"
                      ? "BLOCKED"
                      : "REVIEW"}
                </span>
              </div>
              <div className="detail-title">
                <span className="detail-icon">
                  <Icon
                    name={selected.verdict === "BLOCK" ? "x" : "shield"}
                    size={26}
                  />
                </span>
                <div>
                  <h3>{selected.tool.tool_id}</h3>
                  <p>
                    {selected.tool.source} · audit/{selected.audit_id}
                  </p>
                </div>
              </div>
              <div className="detail-grid">
                <div>
                  <span>Verdict</span>
                  <strong>
                    {selected.verdict === "PASS"
                      ? "Safe to connect"
                      : selected.verdict === "BLOCK"
                        ? "Connection denied"
                        : selected.consent_decision === "ALLOW_ONCE"
                          ? "Approved once"
                          : "Consent pending"}
                  </strong>
                </div>
                <div>
                  <span>Probes executed</span>
                  <strong>{selected.probes_executed.length}</strong>
                </div>
                <div>
                  <span>Sandbox</span>
                  <strong>{selected.sandbox.provider}</strong>
                </div>
                <div>
                  <span>Receipt version</span>
                  <strong>{selected.receipt_version}</strong>
                </div>
              </div>
              <div className="signature-block">
                <span>
                  <Icon name="check" size={15} />{" "}
                  {selected.signature.algorithm.toUpperCase()} SIGNED
                </span>
                <code>
                  {selected.signature.public_key_id} ·{" "}
                  {selected.signature.payload_hash_sha256.slice(0, 16)}
                </code>
              </div>
              <div className="detail-actions">
                <button
                  type="button"
                  onClick={() => copy(selected.audit_id, "Audit ID")}
                >
                  <Icon name="clipboard" /> Copy ID
                </button>
                <button
                  type="button"
                  onClick={() =>
                    copy(JSON.stringify(selected, null, 2), "Receipt JSON")
                  }
                >
                  <Icon name="code" /> Export JSON
                </button>
              </div>
              <p className="detail-note">
                Tamper-test this receipt below: edit any field, then re-verify and
                watch the backend reject the modified payload.
              </p>
            </aside>
          ) : (
            <div className="receipt-detail">
              <div className="detail-top">
                <span>RECEIPT / —</span>
                <span className="verdict-badge">empty</span>
              </div>
              <div className="detail-title">
                <span className="detail-icon">
                  <Icon name="file" size={26} />
                </span>
                <div>
                  <h3>No receipt selected</h3>
                  <p>Run an audit to create the first signed evidence record.</p>
                </div>
              </div>
            </div>
          )}
        </div>
      </section>

      {selected && (
        <section className="lab-evidence shell">
          <div className="evidence-heading">
            <h2>Tamper lab</h2>
            <span className="detail-sync">
              <i /> {selected.timestamp_utc}
            </span>
          </div>
          <div className="evidence-grid">
            <DiffPanel receipt={selected} />
            <ReceiptInspectorPanel receipt={selected} apiBaseUrl={apiBaseUrl} />
          </div>
        </section>
      )}

      <section className="lab-cta shell">
        <span className="cta-kicker">
          <i /> VERIFIABLE BY DESIGN
        </span>
        <h2>Every connection leaves a trail.</h2>
        <p>
          Receipts are portable, tamper-evident, and ready for CI policy enforcement.
        </p>
        <Link className="button primary" href="/#audit">
          Run a new audit <Icon name="arrow" />
        </Link>
      </section>
    </div>
  );
}
