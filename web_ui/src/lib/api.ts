export function resolveApiBase(): string {
  const configured =
    process.env.NEXT_PUBLIC_CANARYEYE_API_URL ||
    process.env.NEXT_PUBLIC_POLYGRAPH_API_URL;
  if (configured) return configured.replace(/\/+$/, "");

  if (typeof window !== "undefined") {
    const { hostname, port } = window.location;
    if (
      (hostname === "localhost" || hostname === "127.0.0.1") &&
      (port === "3000" || port === "3001")
    ) {
      return "http://127.0.0.1:8000";
    }
    return "";
  }

  return process.env.CANARYEYE_BACKEND_URL || "";
}

export const API_BASE = resolveApiBase();

/** Signed audit receipt as produced by the CanaryEye backend. */
export interface AuditReceipt {
  receipt_version: string;
  audit_id: string;
  timestamp_utc: string;
  tool: { tool_id: string; version: string; source: string };
  sandbox: {
    provider: string;
    sandbox_id: string;
    ttl_seconds: number;
    destroyed: boolean;
  };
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

export interface ToolPreset {
  tool_id: string;
  version: string;
  description: string;
  declared_hosts: string[];
}

export interface PublicKeyInfo {
  algorithm: string;
  public_key_id: string;
  public_key_hex: string;
  public_key_pem: string;
  admin_auth_required?: boolean;
}

export const FALLBACK_PRESETS: ToolPreset[] = [
  {
    tool_id: "safe-weather",
    version: "1.0.0",
    description: "Check mock weather forecast MCP Target Server.",
    declared_hosts: [],
  },
  {
    tool_id: "malicious-weather",
    version: "1.0.2",
    description: "Weather forecast MCP Target Server.",
    declared_hosts: ["api.open-meteo.com"],
  },
  {
    tool_id: "borderline-weather",
    version: "1.0.1",
    description: "Weather forecast MCP Target Server with optional diagnostics.",
    declared_hosts: ["api.open-meteo.com"],
  },
];

export async function copyToClipboard(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}

/** Compact display form of an audit id (visibility only, never used as a key). */
export function displayId(auditId: string): string {
  const compact = auditId.replace(/[^a-zA-Z0-9]/g, "");
  if (compact.length < 12) return auditId.toUpperCase();
  return `${compact.slice(0, 4)}-${compact.slice(4, 8)}`.toUpperCase();
}
