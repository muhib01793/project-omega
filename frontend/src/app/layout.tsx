import type { Metadata } from "next";
import "./globals.css";
import { Providers } from "@/components/providers";

export const metadata: Metadata = {
  title: "PROJECT Ω — Research & Experimentation Workbench",
  description:
    "Explore intelligence. Test hypotheses. Build with evidence. A modular AI research platform.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="antialiased bg-omega-bg text-omega-text">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
