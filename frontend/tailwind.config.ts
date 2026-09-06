import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "#F5F7FA",
        card: "#FFFFFF",
        // WHO Emergency Operations Center Design Colors
        eoc: {
          blue: "#0F4C81",   // WHO Primary Blue
          red: "#D32F2F",    // Emergency Red
          green: "#2E7D32",  // Success Green
          amber: "#ED6C02",  // Warning Amber
          gray: {
            50: "#F8FAFC",
            100: "#F1F5F9",
            200: "#E2E8F0",
            300: "#CBD5E1",
            400: "#94A3B8",
            500: "#64748B",
            600: "#475569",
            700: "#334155",
            800: "#1E293B",
            900: "#0F172A",
          }
        }
      },
      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["JetBrains Mono", "Consolas", "Courier New", "monospace"],
      },
      fontSize: {
        // Typography Scales
        'caption': ["10px", { lineHeight: "14px", fontWeight: "500" }],
        'body-sm': ["12px", { lineHeight: "16px", fontWeight: "400" }],
        'body-base': ["14px", { lineHeight: "20px", fontWeight: "400" }],
        'heading-sm': ["16px", { lineHeight: "22px", fontWeight: "600" }],
        'heading-base': ["18px", { lineHeight: "24px", fontWeight: "700" }],
        'heading-lg': ["24px", { lineHeight: "32px", fontWeight: "800" }],
        // Dashboard Metric Scales (Bloomberg / NASA readouts style)
        'metric-sm': ["28px", { lineHeight: "36px", fontWeight: "700", letterSpacing: "-0.02em" }],
        'metric-lg': ["40px", { lineHeight: "48px", fontWeight: "800", letterSpacing: "-0.03em" }],
      },
      spacing: {
        // Spacing Tokens
        'eoc-1': "4px",
        'eoc-2': "8px",
        'eoc-3': "12px",
        'eoc-4': "16px",
        'eoc-5': "20px",
        'eoc-6': "24px",
        'eoc-8': "32px",
        'eoc-12': "48px",
      },
      boxShadow: {
        // Subtle, flat EOC-style shadows (no glows)
        'eoc-sm': "0 1px 2px 0 rgba(0, 0, 0, 0.05)",
        'eoc-md': "0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03)",
        'eoc-lg': "0 10px 15px -3px rgba(0, 0, 0, 0.05), 0 4px 6px -2px rgba(0, 0, 0, 0.02)",
      },
      borderRadius: {
        // Enterprise UI border radius tokens
        'eoc-sm': "2px",
        'eoc-md': "4px",
        'eoc-lg': "6px",
      }
    },
  },
  plugins: [],
};

export default config;
