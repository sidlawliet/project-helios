import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        helios: {
          50: "#f0f4ff",
          100: "#dbe5ff",
          200: "#baceff",
          300: "#8faeff",
          400: "#6388ff",
          500: "#3b5fff",
          600: "#2a3df5",
          700: "#2230e0",
          800: "#1f29b4",
          900: "#1f288e",
          950: "#131856",
        },
        brand: {
          black: "#050505",
          white: "#f8f9fa",
          accent: "#22c55e", // subtle emerald tint for accent
        },
      },
      fontFamily: {
        sans: ["Geist", "system-ui", "sans-serif"],
        mono: ["Geist Mono", "monospace"],
      },
      animation: {
        "pulse-slow": "pulse 3s ease-in-out infinite",
        "fade-in": "fadeIn 0.5s ease-out",
        "slide-up": "slideUp 0.5s ease-out",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(10px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
    },
  },
  plugins: [],
};

export default config;
