import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        omega: {
          bg: "#080c16",
          surface: "#0d1323",
          elevated: "#121a2f",
          border: "#1e2942",
          borderStrong: "#2d3c5e",
          text: "#f1f5f9",
          muted: "#94a3b8",
          subtle: "#64748b",
          indigo: "#6366f1",
          violet: "#8b5cf6",
          cyan: "#22d3ee",
        },
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "Consolas", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
