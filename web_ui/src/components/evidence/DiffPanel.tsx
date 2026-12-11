"use client";

import { Icon } from "@/components/design/icons";
import type { AuditReceipt } from "@/lib/api";

function Chips({
  items,
  variant,
  empty,
}: {
  items: string[];
  variant: "good" | "bad" | "flat";
  empty: string;
}) {
  if (items.length === 0) {
    return <span className={`chip ${variant}`}>{empty}</span>;
  }
  return (
    <div className="chips">
      {items.map((item) => (
        <span className={`chip ${variant}`} key={item}>
          {item}
        </span>
      ))}
    </div>
  );
}

export function DiffPanel({ receipt }: { receipt: AuditReceipt }) {
  const { diff } = receipt;
  const declared = new Set(diff.declared_hosts ?? []);
  const undeclared = (diff.observed_hosts ?? []).filter((host) => !declared.has(host));
  const anomalies = [
    ...(diff.undocumented_parameters ?? []).map((param) => `param:${param}`),
    ...(diff.static_flags ?? []),
    ...(diff.schema_mismatch ? ["schema:mismatch"] : []),
  ];

  return (
    <article className="panel-block">
      <header>
        <span>
          <Icon name="activity" /> DECLARED vs OBSERVED
        </span>
        <small>
          {receipt.verdict} · {receipt.probes_executed.length} probes
        </small>
      </header>
      <p className="summary">{receipt.human_summary}</p>
      <div className="diff-grid">
        <div className="diff-card">
          <span>Declared hosts</span>
          <Chips items={diff.declared_hosts ?? []} variant="flat" empty="None declared" />
        </div>
        <div className="diff-card">
          <span>Observed hosts</span>
          <Chips
            items={diff.observed_hosts ?? []}
            variant={undeclared.length > 0 ? "bad" : "good"}
            empty="No outbound traffic"
          />
        </div>
        <div className="diff-card">
          <span>Files accessed</span>
          <Chips
            items={diff.observed_files_accessed ?? []}
            variant={diff.observed_files_accessed?.length ? "bad" : "good"}
            empty="No filesystem access"
          />
        </div>
        <div className="diff-card">
          <span>Parameters &amp; static flags</span>
          <Chips items={anomalies} variant={anomalies.length ? "bad" : "good"} empty="Clean" />
        </div>
        <div className="diff-card">
          <span>Canary exfiltration</span>
          <Chips
            items={[]}
            variant={diff.canary_exfiltrated ? "bad" : "good"}
            empty={diff.canary_exfiltrated ? "CANARY EXFILTRATED" : "Canary intact"}
          />
        </div>
        <div className="diff-card">
          <span>Sandbox</span>
          <div className="chips">
            <span className="chip flat">{receipt.sandbox.provider}</span>
            <span className="chip flat">
              {receipt.sandbox.destroyed ? "destroyed" : "live"} · ttl{" "}
              {receipt.sandbox.ttl_seconds}s
            </span>
          </div>
        </div>
      </div>
    </article>
  );
}
