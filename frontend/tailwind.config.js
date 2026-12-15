/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        forest: {
          950: '#0D2419',
          900: '#143628',
          800: '#1B4332',
          700: '#245943',
          600: '#2D6A4F',
          100: '#E6EFEA',
          50: '#F3F7F5',
        },
        cream: {
          50: '#FFFDF9',
          100: '#FAF6EE',
          200: '#F2EBD9',
          300: '#E5DAC2',
        },
        terracotta: {
          400: '#E88D52',
          500: '#D97736',
          600: '#C26122',
          100: '#FCECE1',
        },
      },
      fontFamily: {
        display: ['"Playfair Display"', 'Georgia', 'serif'],
        sans: ['"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        soft: '0 10px 30px -10px rgba(20, 54, 40, 0.08)',
        card: '0 4px 20px -4px rgba(20, 54, 40, 0.06)',
      },
    },
  },
  plugins: [],
}
