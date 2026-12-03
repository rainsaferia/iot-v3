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
      <body style={{ fontFamily: "system-ui, sans-serif", margin: 0, padding: "2rem" }}>
        {children}
      </body>
    </html>
  );
}
