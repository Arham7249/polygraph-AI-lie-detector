"use client";

import { useState } from "react";
import { Icon } from "@/components/design/icons";

export function NoticeBanner() {
  const [visible, setVisible] = useState(true);
  if (!visible) return null;

  return (
    <aside className="notice shell">
      <span className="notice-icon">
        <Icon name="shield" size={26} />
      </span>
      <div>
        <strong>Zero-trust MCP auditing</strong>
        <p>
          Quarantine any MCP server with synthetic canaries before your agent
          connects. Configure your agent, run the probe, then inspect a signed
          receipt.
        </p>
      </div>
      <button onClick={() => setVisible(false)} aria-label="Dismiss notice">
        <Icon name="x" />
      </button>
    </aside>
  );
}
