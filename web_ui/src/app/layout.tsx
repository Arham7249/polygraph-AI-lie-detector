import type { Metadata } from "next";
import {
  DM_Mono,
  Instrument_Sans,
  JetBrains_Mono,
  Manrope,
} from "next/font/google";
import "./globals.css";
import "./figma.css";
import "./runtime.css";

const instrumentSans = Instrument_Sans({
  subsets: ["latin"],
  variable: "--font-instrument",
});

const manrope = Manrope({
  subsets: ["latin"],
  variable: "--font-manrope",
});

const dmMono = DM_Mono({
  subsets: ["latin"],
  weight: ["400", "500"],
  variable: "--font-dmmono",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-jetbrains",
});

export const metadata: Metadata = {
  title: "CanaryEye — MCP Lie Detector",
  description:
    "Free, open-source MCP security auditing with ephemeral sandboxes, synthetic Canaries, and Ed25519 receipts.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${instrumentSans.variable} ${manrope.variable} ${jetbrainsMono.variable} ${dmMono.variable}`}
    >
      <body>{children}</body>
    </html>
  );
}
