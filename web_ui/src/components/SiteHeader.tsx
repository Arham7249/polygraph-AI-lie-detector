"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Icon, LogoMark } from "@/components/design/icons";

export type ApiState = boolean | null;

const LINKS = [
  { href: "/", label: "Connect & Audit", icon: "activity" as const },
  { href: "/receipts", label: "Receipts & Lab", icon: "file" as const },
];

export function SiteHeader({ apiOnline }: { apiOnline: ApiState }) {
  const pathname = usePathname();
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    setMenuOpen(false);
  }, [pathname]);

  return (
    <header className="site-header">
      <Link className="brand" href="/" aria-label="CanaryEye home">
        <LogoMark />
        <span>
          <strong>CanaryEye</strong>
        </span>
      </Link>

      <button
        className="mobile-menu"
        onClick={() => setMenuOpen((open) => !open)}
        aria-label="Toggle navigation"
        aria-expanded={menuOpen}
      >
        <Icon name={menuOpen ? "x" : "menu"} />
      </button>

      <nav className={menuOpen ? "nav open" : "nav"} aria-label="Workspace">
        {LINKS.map((link) => {
          const active =
            link.href === "/" ? pathname === "/" : pathname.startsWith(link.href);
          return (
            <Link
              key={link.href}
              className={active ? "active" : ""}
              href={link.href}
              aria-current={active ? "page" : undefined}
            >
              <Icon name={link.icon} /> {link.label}
            </Link>
          );
        })}
        <span
          className={`api-status ${
            apiOnline === null ? "pending" : apiOnline ? "online" : "offline"
          }`}
          title={
            apiOnline === null
              ? "Checking backend"
              : apiOnline
                ? "Backend reachable"
                : "Backend unreachable"
          }
        >
          <i />
          {apiOnline === null ? "LINK…" : apiOnline ? "API LIVE" : "API OFFLINE"}
        </span>
      </nav>
    </header>
  );
}
