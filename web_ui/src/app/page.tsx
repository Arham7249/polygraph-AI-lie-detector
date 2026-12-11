"use client";

import { useCallback, useEffect, useState } from "react";
import { AuditSection } from "@/components/audit/AuditSection";
import { ConnectSection } from "@/components/audit/ConnectSection";
import { Hero } from "@/components/audit/Hero";
import { HowSection } from "@/components/audit/HowSection";
import { NoticeBanner } from "@/components/audit/NoticeBanner";
import { EyeField } from "@/components/EyeField";
import { PageFooter } from "@/components/PageFooter";
import { SiteHeader } from "@/components/SiteHeader";
import { Toaster } from "@/components/Toast";
import { API_BASE, type AuditReceipt } from "@/lib/api";

export default function AuditPage() {
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);
  const [receipt, setReceipt] = useState<AuditReceipt | null>(null);

  const checkHealth = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE}/health`);
      setApiOnline(response.ok);
    } catch {
      setApiOnline(false);
    }
  }, []);

  useEffect(() => {
    checkHealth();
    const timer = setInterval(() => {
      if (!document.hidden) checkHealth();
    }, 15000);
    return () => clearInterval(timer);
  }, [checkHealth]);

  const handleReceipt = useCallback((next: AuditReceipt) => {
    setReceipt(next);
    try {
      const raw = window.sessionStorage.getItem("canaryeye:session-receipts");
      const previous = raw ? (JSON.parse(raw) as AuditReceipt[]) : [];
      const merged = [next, ...previous.filter((item) => item.audit_id !== next.audit_id)];
      window.sessionStorage.setItem(
        "canaryeye:session-receipts",
        JSON.stringify(merged.slice(0, 25))
      );
    } catch {
      // session storage unavailable: the ledger still has the receipt
    }
  }, []);

  return (
    <main>
      <EyeField />
      <SiteHeader apiOnline={apiOnline} />
      <Hero />
      <NoticeBanner />
      <ConnectSection apiBaseUrl={API_BASE} receipt={receipt} />
      <AuditSection
        apiBaseUrl={API_BASE}
        receipt={receipt}
        onReceipt={handleReceipt}
      />
      <HowSection />
      <PageFooter />
      <Toaster />
    </main>
  );
}
