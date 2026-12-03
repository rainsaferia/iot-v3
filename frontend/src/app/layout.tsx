import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "ZORIVA IoT AI Harness",
  description: "AI-Powered IoT Dashboard Builder & Intelligence Platform",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body
        style={{
          fontFamily: "system-ui, -apple-system, sans-serif",
          margin: 0,
          backgroundColor: "#020617",
          color: "#f8fafc",
        }}
      >
        {children}
      </body>
    </html>
  );
}
