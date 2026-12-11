"use client";

import React from "react";

export type IconName =
  | "activity"
  | "arrow"
  | "check"
  | "clipboard"
  | "code"
  | "file"
  | "globe"
  | "menu"
  | "server"
  | "shield"
  | "terminal"
  | "x";

const PATHS: Record<IconName, React.ReactNode> = {
  activity: <path d="M3 12h4l2.5-7 5 14 2.5-7h4" />,
  arrow: (
    <>
      <path d="M5 12h14" />
      <path d="m14 7 5 5-5 5" />
    </>
  ),
  check: <path d="m5 12 4 4L19 6" />,
  clipboard: (
    <>
      <rect x="8" y="4" width="8" height="4" rx="1" />
      <path d="M9 6H6a2 2 0 0 0-2 2v11a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-2" />
    </>
  ),
  code: (
    <>
      <path d="m8 9-3 3 3 3" />
      <path d="m16 9 3 3-3 3" />
      <path d="m14 5-4 14" />
    </>
  ),
  file: (
    <>
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z" />
      <path d="M14 2v6h6M8 13h8M8 17h5" />
    </>
  ),
  globe: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18M12 3c3 3.5 3 14 0 18M12 3c-3 3.5-3 14 0 18" />
    </>
  ),
  menu: <path d="M4 7h16M4 12h16M4 17h16" />,
  server: (
    <>
      <rect x="3" y="4" width="18" height="6" rx="2" />
      <rect x="3" y="14" width="18" height="6" rx="2" />
      <path d="M7 7h.01M7 17h.01" />
    </>
  ),
  shield: (
    <>
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z" />
      <path d="m9 12 2 2 4-4" />
    </>
  ),
  terminal: <path d="m4 17 6-6-6-6M12 19h8" />,
  x: <path d="M6 6l12 12M18 6 6 18" />,
};

export function Icon({ name, size = 20 }: { name: IconName; size?: number }) {
  return (
    <svg
      aria-hidden="true"
      fill="none"
      height={size}
      stroke="currentColor"
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth="1.8"
      viewBox="0 0 24 24"
      width={size}
    >
      {PATHS[name]}
    </svg>
  );
}

export function LogoMark({ compact = false }: { compact?: boolean }) {
  return (
    <svg
      aria-hidden="true"
      className={compact ? "brand-mark compact" : "brand-mark"}
      viewBox="0 0 48 48"
    >
      <circle cx="24" cy="24" fill="#08090c" r="23" />
      <path
        d="M7.5 24C14.2 14.1 23 11.3 31.4 14.8c4 1.7 7.1 4.7 9.1 9.2-4.4 8.7-12.3 12.2-20.2 9.5C14.7 31.7 10.6 28.4 7.5 24Z"
        fill="#ff4b00"
      />
      <path
        d="M14.3 25.1c4.6-6.8 11.8-9.2 19.2-6.1-4.1.8-7 3.3-8.1 7.4-2.7-2.2-6.7-2.9-11.1-1.3Z"
        fill="#08090c"
      />
      <path
        d="m17.1 27.1 4.7.1 2.2-5.5 3.5 10 2.7-6.1 4.4.1"
        fill="none"
        stroke="#08090c"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.8"
      />
      <circle cx="31.8" cy="20.3" fill="#fff7f1" r="1.25" />
    </svg>
  );
}
