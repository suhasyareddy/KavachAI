/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: "class",
  content: [
    "./app/**/*.{js,jsx,ts,tsx,mdx}",
    "./components/**/*.{js,jsx,ts,tsx,mdx}",
    "./context/**/*.{js,jsx,ts,tsx,mdx}",
    "./data/**/*.{js,jsx,ts,tsx,mdx}",
    "./lib/**/*.{js,jsx,ts,tsx,mdx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: [
          "Outfit",
          "system-ui",
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "Noto Sans Kannada",
          "Noto Sans Devanagari",
          "Noto Sans Telugu",
          "sans-serif",
        ],
      },
      colors: {
        cyber: {
          bg: "#010503",
          surface: "rgba(3, 16, 10, 0.72)",
          emerald: "#35f2a0",
          mint: "#b8ffd9",
          lime: "#a6f04a",
          text: "#eafff3",
          muted: "#cfeedd",
          dim: "#8fcfae",
        },
      },
      boxShadow: {
        cyber:
          "0 8px 32px rgba(0, 0, 0, 0.55), 0 0 0 1px rgba(120, 255, 190, 0.14)",
        "cyber-glow":
          "0 0 28px rgba(53, 242, 160, 0.25), 0 12px 36px rgba(0, 0, 0, 0.65)",
      },
      keyframes: {
        "sos-pulse": {
          "0%, 100%": {
            boxShadow:
              "0 0 0 0 rgba(239, 68, 68, 0.55), 0 0 18px rgba(239, 68, 68, 0.35)",
          },
          "50%": {
            boxShadow:
              "0 0 0 10px rgba(239, 68, 68, 0), 0 0 26px rgba(239, 68, 68, 0.55)",
          },
        },
        "kv-enter": {
          "0%": {
            opacity: "0",
            transform: "translate3d(0, 18px, 0)",
            filter: "blur(6px)",
          },
          "100%": {
            opacity: "1",
            transform: "translate3d(0, 0, 0)",
            filter: "blur(0px)",
          },
        },
      },
      animation: {
        "sos-pulse": "sos-pulse 1.9s ease-in-out infinite",
        "kv-enter": "kv-enter 0.55s cubic-bezier(0.22, 1, 0.36, 1) forwards",
      },
    },
  },
  plugins: [],
};
