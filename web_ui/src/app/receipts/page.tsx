"use client";

import { useEffect, useState } from "react";
import { EyeField } from "@/components/EyeField";
import { PageFooter } from "@/components/PageFooter";
import { ReceiptsLab } from "@/components/receipts/ReceiptsLab";
import { SiteHeader } from "@/components/SiteHeader";
import { Toaster } from "@/components/Toast";
import { API_BASE, type AuditReceipt } from "@/lib/api";

const SESSION_KEY = "canaryeye:session-receipts";

function readSessionReceipts(): AuditReceipt[] {
  try {
    const raw = window.sessionStorage.getItem(SESSION_KEY);
    return raw ? (JSON.parse(raw) as AuditReceipt[]) : [];
  } catch {
    return [];
  }
}

export default function ReceiptsPage() {
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);
  const [sessionReceipts, setSessionReceipts] = useState<AuditReceipt[]>([]);

  useEffect(() => {
    setSessionReceipts(readSessionReceipts());
    const check = async () => {
      try {
        const response = await fetch(`${API_BASE}/health`);
        setApiOnline(response.ok);
      } catch {
        setApiOnline(false);
      }
    };
    check();
    const timer = setInterval(() => {
      if (!document.hidden) check();
    }, 15000);
    return () => clearInterval(timer);
  }, []);

  return (
    <main>
      <EyeField />
      <SiteHeader apiOnline={apiOnline} />
      <ReceiptsLab apiBaseUrl={API_BASE} sessionReceipts={sessionReceipts} />
      <PageFooter />
      <Toaster />
    </main>
  );
}
