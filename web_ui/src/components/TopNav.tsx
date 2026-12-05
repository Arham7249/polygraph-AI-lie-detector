"use client";

import React from "react";
import { Activity, FileText, Gamepad2, RefreshCw } from "lucide-react";

export type DashboardTab = "audit" | "demo" | "receipts";

interface TopNavProps {
  activeTab: DashboardTab;
  onTabChange: (tab: DashboardTab) => void;
  apiOnline: boolean | null;
  onRetryHealth: () => void;
}

const TABS: { id: DashboardTab; label: string; icon: React.ReactNode }[] = [
  { id: "audit", label: "Audit & Connect", icon: <Activity className="h-4 w-4" /> },
  { id: "demo", label: "Demo Arena", icon: <Gamepad2 className="h-4 w-4" /> },
  { id: "receipts", label: "Receipts & Lab", icon: <FileText className="h-4 w-4" /> },
];

export function TopNav({
  activeTab,
  onTabChange,
  apiOnline,
  onRetryHealth,
}: TopNavProps) {
  return (
    <header className="sticky top-0 z-30 border-b border-[#00211d] bg-[#001412]/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-5 lg:px-14">
        <div className="flex items-center gap-3">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/figma/b5cd7.svg"
            alt="Polygraph"
            width={36}
            height={36}
            className="h-9 w-9 shrink-0 object-contain"
          />
          <div className="flex flex-col leading-[1.3]">
            <span className="text-[24px] font-semibold tracking-[-0.48px] text-white">
              Polygraph
            </span>
            <span className="text-[10px] font-medium tracking-[0.04em] text-[#99DBD4]">
              MCP LIE DETECTOR
            </span>
          </div>
        </div>

        <nav
          aria-label="Workspace navigation"
          className="flex flex-1 items-center justify-center gap-2 overflow-x-auto"
        >
          {TABS.map((tab) => {
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => onTabChange(tab.id)}
                className={`inline-flex items-center gap-2 whitespace-nowrap rounded-[6px] px-[18px] py-[10px] text-[15px] font-medium tracking-[-0.3px] transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-[#00A693] ${
                  active
                    ? "bg-[#00211D] text-white"
                    : "text-[#99DBD4] hover:bg-[#00211D]/50 hover:text-white"
                }`}
              >
                {tab.icon}
                <span>{tab.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="flex items-center gap-2">
          <span
            className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 font-mono text-[11px] font-medium ${
              apiOnline === true
                ? "border-[#004B49] bg-[#00211D] text-[#66CABE]"
                : apiOnline === false
                  ? "border-red-500/40 bg-red-950/50 text-red-300"
                  : "border-[#00211D] bg-[#00211D] text-[#99DBD4]"
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                apiOnline === true
                  ? "bg-[#00A693]"
                  : apiOnline === false
                    ? "bg-red-400"
                    : "bg-[#99DBD4]"
              }`}
            />
            {apiOnline === true ? "API Online" : apiOnline === false ? "API Offline" : "Checking..."}
          </span>
          {apiOnline === false && (
            <button
              onClick={onRetryHealth}
              title="Retry backend health check"
              className="inline-flex items-center gap-1 rounded-[6px] border border-[#004B49] bg-[#00211D] px-2.5 py-1.5 text-[11px] font-medium text-[#99DBD4] hover:text-white"
            >
              <RefreshCw className="h-3 w-3" />
              Retry
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
