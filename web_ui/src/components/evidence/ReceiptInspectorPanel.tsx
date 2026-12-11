"use client";

import { useEffect, useState } from "react";
import { Icon } from "@/components/design/icons";
import { showToast } from "@/components/Toast";
import { copyToClipboard, displayId, type AuditReceipt } from "@/lib/api";

interface ReceiptInspectorPanelProps {
  receipt: AuditReceipt;
  apiBaseUrl: string;
}

export function ReceiptInspectorPanel({
  receipt,
  apiBaseUrl,
}: ReceiptInspectorPanelProps) {
  const [verified, setVerified] = useState<boolean | null>(null);
  const [verifying, setVerifying] = useState(false);
  const [editing, setEditing] = useState(false);
  const [rawJson, setRawJson] = useState(() => JSON.stringify(receipt, null, 2));
  const [parseError, setParseError] = useState<string | null>(null);

  const signatureHash = receipt.signature?.payload_hash_sha256 ?? "";

  useEffect(() => {
    setRawJson(JSON.stringify(receipt, null, 2));
    setVerified(null);
    setParseError(null);
    setEditing(false);
  }, [receipt.audit_id, signatureHash, receipt]);

  const verify = async () => {
    setVerifying(true);
    setParseError(null);
    try {
      const payload = editing ? JSON.parse(rawJson) : receipt;
      const response = await fetch(`${apiBaseUrl}/api/receipt/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ receipt: payload }),
      });
      const data = await response.json();
      setVerified(Boolean(data.valid));
    } catch (error) {
      setParseError(error instanceof Error ? error.message : "Invalid JSON");
      setVerified(false);
    } finally {
      setVerifying(false);
    }
  };

  const copyJson = async () => {
    const payload = editing ? rawJson : JSON.stringify(receipt, null, 2);
    if (await copyToClipboard(payload)) showToast("Receipt JSON copied");
  };

  return (
    <article className="panel-block">
      <header>
        <span>
          <Icon name="file" /> SIGNED RECEIPT
        </span>
        <small>{displayId(receipt.audit_id)}</small>
      </header>

      <div className="signature-block">
        <span>
          <Icon name="check" /> {receipt.signature.algorithm.toUpperCase()} SIGNATURE
        </span>
        <code>
          {receipt.signature.public_key_id} · {signatureHash.slice(0, 12)}
        </code>
      </div>

      <div className="verify-bar" style={{ marginTop: 14 }}>
        <button type="button" className="primary-action" onClick={verify} disabled={verifying}>
          {verifying ? "Verifying…" : "Verify signature"}
        </button>
        <button
          type="button"
          onClick={() => {
            if (editing) setRawJson(JSON.stringify(receipt, null, 2));
            setEditing((value) => !value);
            setVerified(null);
            setParseError(null);
          }}
        >
          {editing ? "Reset JSON" : "Edit JSON (tamper test)"}
        </button>
        <button type="button" onClick={copyJson}>
          <Icon name="clipboard" /> Copy JSON
        </button>
      </div>

      {editing && (
        <textarea
          className="receipt-json editing"
          rows={12}
          value={rawJson}
          spellCheck={false}
          onChange={(event) => {
            setRawJson(event.target.value);
            setVerified(null);
            setParseError(null);
          }}
        />
      )}

      {!editing && (
        <pre className="receipt-json">{JSON.stringify(receipt, null, 2)}</pre>
      )}

      {parseError && <div className="verify-line invalid">JSON parse error: {parseError}</div>}

      {verified === true && (
        <div className="verify-line valid">
          Signature valid — this payload matches the canonical Ed25519 digest.
        </div>
      )}

      {verified === false && !parseError && (
        <div className="verify-line invalid">
          Signature invalid — tampering detected. The backend rejected this payload.
        </div>
      )}
    </article>
  );
}
