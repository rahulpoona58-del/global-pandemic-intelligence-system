import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "var(--background)",
        foreground: "var(--foreground)",
        // WHO Operations tactical terminal color profiles
        cyber: {
          50: "#ecfeff",
          100: "#cffafe",
          400: "#22d3ee",
          500: "#06b6d4",
          950: "#083344"
        },
        emergency: {
          red: "#f43f5e",   // Rose-500: Extreme hotzones
          amber: "#f59e0b", // Amber-500: Warning zones
          yellow: "#eab308", // Yellow-500: Elevated monitoring
          green: "#10b981",  // Emerald-500: Cleared/low zones
        }
      },
      fontFamily: {
        mono: ["Courier New", "Courier", "monospace", "Outfit", "sans-serif"],
      },
      animation: {
        "radar-pulse": "radar 2.5s cubic-bezier(0, 0, 0.2, 1) infinite",
        "scanline-move": "scanline 8s linear infinite",
        "alert-flash": "flash 1.5s ease-in-out infinite",
        "glowing-pulse": "glow 2s ease-in-out infinite"
      },
      keyframes: {
        radar: {
          "0%": { transform: "scale(0.8)", opacity: "0.8" },
          "100%": { transform: "scale(3.5)", opacity: "0" }
        },
        scanline: {
          "0%": { transform: "translateY(-100%)" },
          "100%": { transform: "translateY(100%)" }
        },
        flash: {
          "0%, 100%": { opacity: "1", filter: "brightness(1)" },
          "50%": { opacity: "0.4", filter: "brightness(1.5)" }
        },
        glow: {
          "0%, 100%": { boxShadow: "0 0 5px rgba(6, 182, 212, 0.2)" },
          "50%": { boxShadow: "0 0 20px rgba(6, 182, 212, 0.6)" }
        }
      }
    },
  },
  plugins: [],
};

export default config;
