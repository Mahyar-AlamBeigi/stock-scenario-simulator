/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Vazirmatn", "Tahoma", "Segoe UI", "sans-serif"],
      },
      colors: {
        terminal: {
          bg: "#060b16",
          panel: "#0c1424",
          elevated: "#111c33",
          border: "#1e2d4a",
        },
      },
    },
  },
  plugins: [],
};
