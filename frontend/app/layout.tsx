import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "TaxAssistant | AI-Powered Nigerian Tax Consultant",
  description: "Your senior tax consultant for Nigerian tax audit, planning, and research - powered by advanced AI",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
