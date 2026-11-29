import type { Metadata } from "next";
import Providers from "@/components/Providers";
import "./globals.css";

export const metadata: Metadata = {
  title: "WHO Global Operations EOC // Pandemic Intelligence Command Center",
  description:
    "WHO-style Global Pandemic Intelligence Command Center for verified outbreak surveillance, healthcare capacity monitoring, immunization tracking, anomaly detection, and evidence-grounded AI analysis.",
  keywords: [
    "WHO EOC",
    "Pandemic Intelligence",
    "Epidemiological Surveillance",
    "Healthcare Capacity",
    "Outbreak Forecasting",
  ],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <link
          rel="icon"
          href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🛡️</text></svg>"
        />
      </head>
      <body className="antialiased bg-[#060D1A] text-slate-100 min-h-screen overflow-x-hidden">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
