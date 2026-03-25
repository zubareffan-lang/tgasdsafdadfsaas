/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        bg:      { DEFAULT: "#0a0b0f", 2: "#10121a", 3: "#161925" },
        surface: { DEFAULT: "#1c2030", 2: "#232840", hover: "#2a3150" },
        border:  { DEFAULT: "#2a3150", bright: "#3d4d8a" },
        accent:  { DEFAULT: "#4f72ff", hover: "#6b88ff", muted: "#1e2d6b" },
        teal:    { DEFAULT: "#00d4b8", muted: "#003d38" },
        amber:   { DEFAULT: "#f59e0b", muted: "#3d2800" },
        red:     { DEFAULT: "#ef4444", muted: "#3d0f0f" },
        text:    { DEFAULT: "#e2e8f0", muted: "#8892b0", dim: "#4a5568" },
      },
      fontFamily: {
        sans:  ["'IBM Plex Sans'", "system-ui", "sans-serif"],
        mono:  ["'IBM Plex Mono'", "monospace"],
        display: ["'Space Grotesk'", "sans-serif"],
      },
      animation: {
        "pulse-slow":  "pulse 3s cubic-bezier(0.4,0,0.6,1) infinite",
        "fade-in":     "fadeIn 0.4s ease forwards",
        "slide-up":    "slideUp 0.35s ease forwards",
        "glow-pulse":  "glowPulse 2s ease-in-out infinite",
      },
      keyframes: {
        fadeIn:    { from: { opacity: 0 },                    to: { opacity: 1 } },
        slideUp:   { from: { opacity: 0, transform: "translateY(12px)" }, to: { opacity: 1, transform: "translateY(0)" } },
        glowPulse: { "0%,100%": { boxShadow: "0 0 8px rgba(79,114,255,0.3)" }, "50%": { boxShadow: "0 0 20px rgba(79,114,255,0.7)" } },
      },
      backgroundImage: {
        "grid-dark":  "linear-gradient(rgba(79,114,255,0.03) 1px,transparent 1px),linear-gradient(90deg,rgba(79,114,255,0.03) 1px,transparent 1px)",
        "mesh":       "radial-gradient(at 40% 20%, rgba(79,114,255,0.15) 0px,transparent 50%),radial-gradient(at 80% 0%,rgba(0,212,184,0.1) 0px,transparent 50%)",
      },
      backgroundSize: {
        "grid-dark": "40px 40px",
      },
    },
  },
  plugins: [],
};
