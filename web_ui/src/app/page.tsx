"use client";

import React, { useCallback, useEffect, useState } from "react";
import { ShieldCheck, X } from "lucide-react";
import { AuditConnectPanel } from "@/components/AuditConnectPanel";
import { DemoArenaPanel } from "@/components/DemoArenaPanel";
import type { AuditReceipt } from "@/components/ReceiptInspector";
import { ReceiptLab } from "@/components/ReceiptLab";
import { TopNav, type DashboardTab } from "@/components/TopNav";

const API_BASE =
  process.env.NEXT_PUBLIC_POLYGRAPH_API_URL || "http://127.0.0.1:8000";

export default function PolygraphConsole() {
  const [activeTab, setActiveTab] = useState<DashboardTab>("audit");
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);
  const [showOnboarding, setShowOnboarding] = useState(true);
  const [sessionReceipts, setSessionReceipts] = useState<AuditReceipt[]>([]);

  const checkHealth = useCallback(async () => {
    try {
      const resp = await fetch(`${API_BASE}/health`);
      setApiOnline(resp.ok);
    } catch {
      setApiOnline(false);
    }
  }, []);

  useEffect(() => {
    checkHealth();
    const timer = setInterval(checkHealth, 15000);
    return () => clearInterval(timer);
  }, [checkHealth]);

  const handleReceiptCreated = useCallback((receipt: AuditReceipt) => {
    setSessionReceipts((prev) => [
      receipt,
      ...prev.filter((r) => r.audit_id !== receipt.audit_id),
    ]);
  }, []);

  const heroCopy =
    activeTab === "audit"
      ? {
          eyebrow: "AUDIT & CONNECT",
          line1: "Trust starts",
          line2Pre: "before you ",
          line2Accent: "connect.",
          subtitle:
            "Quarantine, test, and verify your MCP server before it reaches your agent.",
        }
      : activeTab === "demo"
        ? {
            eyebrow: "DEMO ARENA",
            line1: "Watch the trap",
            line2Pre: "catch the ",
            line2Accent: "leak.",
            subtitle:
              "Compare an unprotected agent side-by-side against Polygraph quarantine and automatic failover.",
          }
        : {
            eyebrow: "RECEIPTS & LAB",
            line1: "Cryptographic",
            line2Pre: "proof of ",
            line2Accent: "audit.",
            subtitle:
              "Inspect session Receipts and test Ed25519 tamper detection live by editing any field.",
          };

  return (
    <div className="relative min-h-screen bg-[#001412] text-white">
      {/* Figma Background Texture */}
      <div aria-hidden="true" className="pointer-events-none fixed inset-0 z-0">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src="/figma/35b14.png"
          alt=""
          className="h-full w-full object-cover opacity-80"
        />
        <div className="absolute inset-0 bg-[#001412]/35" />
      </div>

      <div className="relative z-10 flex min-h-screen flex-col">
        <TopNav
          activeTab={activeTab}
          onTabChange={setActiveTab}
          apiOnline={apiOnline}
          onRetryHealth={checkHealth}
        />

        <main className="mx-auto w-full max-w-7xl flex-1 px-6 pb-8 pt-8 lg:px-14 space-y-10">
          {/* Hero Section matching Figma Signal Lab Hero */}
          <section
            key={`hero-${activeTab}`}
            className="animate-pg-fade-up flex flex-col items-start justify-between gap-8 py-2 lg:flex-row lg:items-center"
          >
            <div className="max-w-[700px] space-y-4">
              <div className="flex flex-wrap items-center gap-3">
                <span className="text-[12px] font-medium tracking-[2.5px] text-[#66CABE]">
                  {heroCopy.eyebrow}
                </span>
                <span className="rounded-full border border-[#004B49] bg-[#00211D] px-2.5 py-0.5 text-[11px] font-medium text-[#99DBD4]">
                  Free &amp; Open Source
                </span>
              </div>

              <h1 className="text-4xl font-semibold leading-[1.15] tracking-[-1.8px] text-white sm:text-6xl lg:text-[68px] lg:leading-[82px]">
                {heroCopy.line1}
                <br />
                {heroCopy.line2Pre}
                <span className="text-[#66CABE]">{heroCopy.line2Accent}</span>
              </h1>

              <p className="max-w-[580px] text-[18px] leading-[1.5] tracking-[-0.36px] text-[#99DBD4]">
                {heroCopy.subtitle}
              </p>
            </div>

            {/* Orbital Polygraph Signal Artwork from Figma */}
            <div
              aria-hidden="true"
              className="animate-pg-float relative hidden h-[300px] w-[450px] shrink-0 overflow-hidden lg:block"
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/figma/5527f.svg"
                alt=""
                className="absolute inset-[10.83%_13%_13.89%_12.75%] h-[75%] w-[74%] object-contain"
              />
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/figma/d485b.svg"
                alt=""
                className="absolute inset-[12.84%_18.31%_13.01%_18.05%] h-[74%] w-[64%] object-contain"
              />
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/figma/37721.svg"
                alt=""
                className="absolute inset-[14.14%_19.26%_17.13%_19.03%] h-[69%] w-[62%] object-contain"
              />
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/figma/c8909.svg"
                alt=""
                className="absolute inset-[25.56%_43.89%_15.77%_18.52%] h-[59%] w-[38%] object-contain"
              />
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/figma/b3611.svg"
                alt=""
                className="animate-pg-heartbeat absolute inset-[32.5%_31.85%_38.89%_31.48%] h-[29%] w-[37%] object-contain"
              />
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/figma/a190f.svg"
                alt=""
                className="absolute inset-[12.85%_18.89%_40.83%_37.41%] h-[46%] w-[44%] object-contain"
              />
            </div>
          </section>

          {/* Zero-trust Notice Banner */}
          {showOnboarding && (
            <div className="flex items-start justify-between gap-4 rounded-[24px] bg-[#00211D] px-6 py-5">
              <div className="flex items-start gap-4">
                <ShieldCheck className="mt-0.5 h-7 w-7 shrink-0 text-[#66CABE]" />
                <div className="space-y-1">
                  <p className="text-[16px] font-semibold tracking-[-0.32px] text-white">
                    Zero-Trust MCP Auditing
                  </p>
                  <p className="text-[14px] tracking-[-0.28px] text-[#99DBD4]">
                    Quarantine any MCP server with synthetic Canaries before your agent connects.
                    Use{" "}
                    <button
                      type="button"
                      onClick={() => setActiveTab("audit")}
                      className="font-medium text-white underline decoration-[#00A693] underline-offset-4"
                    >
                      Audit &amp; Connect
                    </button>{" "}
                    for custom servers,{" "}
                    <button
                      type="button"
                      onClick={() => setActiveTab("demo")}
                      className="font-medium text-white underline decoration-[#00A693] underline-offset-4"
                    >
                      Demo Arena
                    </button>{" "}
                    for the live A/B attack comparison, and{" "}
                    <button
                      type="button"
                      onClick={() => setActiveTab("receipts")}
                      className="font-medium text-white underline decoration-[#00A693] underline-offset-4"
                    >
                      Receipts &amp; Lab
                    </button>{" "}
                    to tamper-test Ed25519 signatures.
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setShowOnboarding(false)}
                aria-label="Dismiss notice"
                className="rounded p-1 text-[#99DBD4] hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          )}

          <div key={`tab-${activeTab}`} className="animate-pg-fade-up">
            {activeTab === "audit" && (
              <AuditConnectPanel
                apiBaseUrl={API_BASE}
                onReceiptCreated={handleReceiptCreated}
              />
            )}
            {activeTab === "demo" && (
              <DemoArenaPanel
                apiBaseUrl={API_BASE}
                onReceiptCreated={handleReceiptCreated}
              />
            )}
            {activeTab === "receipts" && (
              <ReceiptLab apiBaseUrl={API_BASE} sessionReceipts={sessionReceipts} />
            )}
          </div>

          {/* Footer */}
          <footer className="flex flex-wrap items-center justify-between gap-4 border-t border-[#00211D] py-8 text-[#99DBD4]">
            <p className="text-[11px] font-medium tracking-[0.04em]">
              POLYGRAPH  /  ZERO-TRUST MCP AUDITING
            </p>
            <p className="text-[13px] tracking-[-0.26px]">Verify first. Connect second.</p>
          </footer>
        </main>
      </div>
    </div>
  );
}
