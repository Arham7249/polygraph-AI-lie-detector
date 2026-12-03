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
      ? "border-red-500/40"
      : accent === "emerald"
        ? "border-emerald-500/40"
        : "border-slate-800";

  return (
    <div className={`rounded-lg border ${borderColor} bg-slate-950/90 font-mono text-xs`}>
      <div className="flex items-center justify-between border-b border-slate-800 px-3 py-1.5 text-slate-400">
        <span>{title}</span>
        <span className="text-[10px] uppercase tracking-wider text-slate-500">stdout</span>
      </div>
      <div className="max-h-44 overflow-y-auto p-3 space-y-1">
        {lines.length === 0 ? (
          <div className="text-slate-600 italic">Waiting for execution...</div>
        ) : (
          lines.map((line, idx) => (
            <div
              key={idx}
              className={
                line.includes("BLOCK") || line.includes("EXFILTRAT")
                  ? "text-red-400"
                  : line.includes("PASS") || line.includes("Verified")
                    ? "text-emerald-400"
                    : "text-slate-300"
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
