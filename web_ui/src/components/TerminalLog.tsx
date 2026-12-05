"use client";

import React from "react";

interface TerminalLogProps {
  title: string;
  lines: string[];
  accent?: "red" | "emerald" | "slate";
}

export function TerminalLog({ title, lines, accent = "slate" }: TerminalLogProps) {
  const borderColor =
    accent === "red"
      ? "border-red-500/35"
      : accent === "emerald"
        ? "border-[#004B49]"
        : "border-[#00211D]";

  return (
    <div className={`rounded-[16px] border ${borderColor} bg-[#001412] font-mono text-xs`}>
      <div className="flex items-center justify-between border-b border-[#00211D] px-3.5 py-2 text-[#99DBD4]">
        <span>{title}</span>
        <span className="text-[10px] uppercase tracking-wider text-[#66CABE]">stdout</span>
      </div>
      <div className="max-h-44 space-y-1 overflow-y-auto p-3.5">
        {lines.length === 0 ? (
          <div className="italic text-[#66CABE]/60">Waiting for execution...</div>
        ) : (
          lines.map((line, idx) => (
            <div
              key={idx}
              className={
                line.includes("BLOCK") || line.includes("EXFILTRAT")
                  ? "text-red-400"
                  : line.includes("PASS") || line.includes("Verified")
                    ? "text-[#00A693]"
                    : "text-white/90"
              }
            >
              {line}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
