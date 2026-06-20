/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{vue,js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#eef7ff',
          100: '#d9ecff',
          200: '#bcdeff',
          300: '#8ec9ff',
          400: '#59a8ff',
          500: '#3384fc',
          600: '#1d65f1',
          700: '#1950de',
          800: '#1b42b4',
          900: '#1c3a8e',
          950: '#152456',
        },
      },
      boxShadow: {
        card: '0 1px 3px 0 rgb(0 0 0 / 0.06), 0 1px 2px -1px rgb(0 0 0 / 0.06)',
        panel: '0 4px 24px -4px rgb(0 0 0 / 0.08)',
      },
    },
  },
  plugins: [],
}
