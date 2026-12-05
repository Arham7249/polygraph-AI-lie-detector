import type { Metadata } from "next";
import { Outfit, JetBrains_Mono } from "next/font/google";
import "./globals.css";

const outfit = Outfit({
  subsets: ["latin"],
  variable: "--font-outfit",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
});

export const metadata: Metadata = {
  title: "Polygraph — MCP Lie Detector",
  description:
    "Free, open-source MCP security auditing with ephemeral sandboxes, synthetic Canaries, and Ed25519 receipts.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${outfit.variable} ${jetbrainsMono.variable} dark`}>
      <body
        className={`${outfit.className} min-h-screen bg-[#001412] text-white antialiased selection:bg-[#00A693]/30 selection:text-white`}
      >
        {children}
      </body>
    </html>
  );
}
