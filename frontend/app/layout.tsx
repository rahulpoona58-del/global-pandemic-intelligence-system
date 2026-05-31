import type { Metadata } from "next";
import Providers from "@/components/Providers";
import "./globals.css";

export const metadata: Metadata = {
  title: "WHO Global Operations EOC // Pandemic Intelligence System",
  description: "WHO Emergency Operations Center (EOC) Global Operations Command Center. Real-time tactical epidemiological tracking, clinical healthcare capacity telemetry, genomic variant mapping, and AI forecasting.",
  keywords: ["WHO", "EOC", "Pandemic Intelligence", "Epidemiology Tracker", "Healthcare Capacity Monitor", "AI Outbreak Forecasting"],
  authors: [{ name: "World Health Organization Operations" }],
  viewport: "width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <head>
        <meta charSet="utf-8" />
        <link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🛡️</text></svg>" />
      </head>
      <body className="antialiased bg-[#09090b] text-[#f4f4f5] overflow-hidden select-none">
        {/* Custom EOC CRT Monitor tactical scanline sweep */}
        <div className="tactical-scanlines" />
        <Providers>
          {children}
        </Providers>
      </body>
    </html>
  );
}

