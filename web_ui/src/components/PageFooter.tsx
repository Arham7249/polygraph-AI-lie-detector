import { LogoMark } from "@/components/design/icons";

export function PageFooter() {
  return (
    <footer className="shell">
      <div className="brand footer-brand">
        <LogoMark compact />
        <span>
          <strong>CanaryEye</strong>
          <small>ZERO-TRUST MCP AUDITING</small>
        </span>
      </div>
      <p>Verify first. Connect second.</p>
    </footer>
  );
}
