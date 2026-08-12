import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Helios — AI Engineering Team",
  description:
    "Transform any GitHub repository into a fully analyzed engineering project with an autonomous AI software company.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen bg-[#050505]">{children}</body>
    </html>
  );
}
