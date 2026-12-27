/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        obsidian: {
          950: "rgb(var(--c-obs-950) / <alpha-value>)",
          900: "rgb(var(--c-obs-900) / <alpha-value>)",
          850: "rgb(var(--c-obs-850) / <alpha-value>)",
          800: "rgb(var(--c-obs-800) / <alpha-value>)",
          700: "rgb(var(--c-obs-700) / <alpha-value>)",
        },
        ivory: "rgb(var(--c-ivory) / <alpha-value>)",
        steel: "rgb(var(--c-steel) / <alpha-value>)",
        line: "rgb(var(--c-line) / <alpha-value>)",
        signal: {
          teal: "rgb(var(--c-teal) / <alpha-value>)",
          cyan: "rgb(var(--c-cyan) / <alpha-value>)",
          amber: "rgb(var(--c-amber) / <alpha-value>)",
          rose: "rgb(var(--c-rose) / <alpha-value>)",
          violet: "rgb(var(--c-violet) / <alpha-value>)",
          emerald: "rgb(var(--c-emerald) / <alpha-value>)",
        },
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "system-ui", "sans-serif"],
        serif: ['"Instrument Serif"', "Georgia", "serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      boxShadow: {
        instrument: "var(--shadow-instrument)",
        glowTeal: "var(--shadow-glow-teal)",
      },
      animation: {
        "pulse-slow": "pulse 3.2s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        "fade-up": "fadeUp 0.65s ease-out both",
      },
      keyframes: {
        fadeUp: {
          "0%": { opacity: "0", transform: "translateY(14px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
    },
  },
  plugins: [],
};
