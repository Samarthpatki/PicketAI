/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        background: '#090a0f',
        surface: '#11131c',
        'surface-hover': '#1a1d2b',
        border: '#232738',
        accent: {
          DEFAULT: '#3b82f6',
          hover: '#2563eb',
          glow: 'rgba(59, 130, 246, 0.15)',
        },
        emerald: {
          glow: 'rgba(16, 185, 129, 0.15)',
        }
      },
    },
  },
  plugins: [],
}
