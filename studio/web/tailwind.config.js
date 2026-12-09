/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        surface: {
          DEFAULT: "#0f1115",
          raised: "#171a21",
          hover: "#1e232c",
        },
        line: "#2a2f3a",
        ink: {
          DEFAULT: "#e6e9ef",
          dim: "#9aa3b2",
          faint: "#6b7280",
        },
        accent: "#4f8cff",
      },
      fontFamily: {
        mono: ["Consolas", "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [],
};
