/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        bg: '#faf7f2',
        surface: '#ffffff',
        'surface-2': '#f5f1eb',
        border: '#e7e1d8',
        text: '#1c1a17',
        muted: '#6b6459',
        accent: {
          DEFAULT: '#0f766e',
          light: '#e0f2f0',
          fg: '#ffffff',
        },
        success: {
          DEFAULT: '#2f7d4f',
          light: '#dcf4e9',
        },
        warning: {
          DEFAULT: '#b8791b',
          light: '#fef3cd',
        },
        danger: {
          DEFAULT: '#b3401f',
          light: '#fde8e3',
        },
      },
      fontFamily: {
        display: ['Fraunces', 'Georgia', 'serif'],
        body: ['Hanken Grotesk', 'system-ui', 'sans-serif'],
        sans: ['Hanken Grotesk', 'system-ui', 'sans-serif'],
      },
      borderRadius: {
        DEFAULT: '14px',
        sm: '8px',
        lg: '20px',
        xl: '28px',
      },
      boxShadow: {
        card: '0 1px 2px rgba(28,26,23,.05), 0 8px 24px rgba(28,26,23,.06)',
        'card-hover': '0 4px 6px rgba(28,26,23,.05), 0 12px 32px rgba(28,26,23,.09)',
      },
    },
  },
  plugins: [],
}
