/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      fontFamily: { display: ['"Space Grotesk"', "system-ui", "sans-serif"], mono: ['"JetBrains Mono"', "ui-monospace", "Consolas", "monospace"] },
      colors: { ink: { 950: "#060913", 900: "#0a0f1e", 800: "#0f1629" }, neon: { cyan: "rgb(var(--c1) / <alpha-value>)", violet: "rgb(var(--c2) / <alpha-value>)", mint: "#34d399", rose: "#fb7185", amber: "#fbbf24" } },
      keyframes: {
        sweep: { to: { transform: "rotate(360deg)" } },
        floaty: { "0%,100%": { transform: "translateY(0)" }, "50%": { transform: "translateY(-8px)" } },
        pulseRing: { "0%": { transform: "scale(.6)", opacity: ".7" }, "100%": { transform: "scale(1.6)", opacity: "0" } },
        rise: { from: { opacity: "0", transform: "translateY(10px)" }, to: { opacity: "1", transform: "none" } },
        shimmer: { to: { backgroundPosition: "200% center" } },
      },
      animation: { sweep: "sweep 5s linear infinite", floaty: "floaty 5s ease-in-out infinite", pulseRing: "pulseRing 2.4s ease-out infinite", rise: "rise .5s ease both", shimmer: "shimmer 6s linear infinite" },
    },
  },
  plugins: [],
};
