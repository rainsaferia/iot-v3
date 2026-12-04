import type { Metadata } from "next";
import "@/styles/hmi.css";

export const metadata: Metadata = {
  title: "ZORIVA IoT AI Harness — Precision HMI",
  description: "Cross-Industry AI-Powered IoT Dashboard Builder & Intelligence Platform",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="id" data-hmi-theme="daylight">
      <body>{children}</body>
    </html>
  );
}
