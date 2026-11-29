import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "#060D1A",
        surface: "#0B1526",
        panel: "#111E33",
        eoc: {
          navy: "#060D1A",
          slate: "#0B1526",
          card: "#111E33",
          border: "#1E2E4A",
          cyan: "#38BDF8",
          blue: "#0EA5E9",
          red: "#F43F5E",
          green: "#10B981",
          amber: "#F59E0B",
        },
      },
      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["JetBrains Mono", "Consolas", "Courier New", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
