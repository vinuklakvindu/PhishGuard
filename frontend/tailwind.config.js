/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    fontSize: {
      xs: ['12px', '16px'],
      sm: ['14px', '20px'],
      base: ['16px', '24px'],
      lg: ['20px', '28px'],
      xl: ['24px', '32px'],
      '2xl': ['32px', '40px'],
      '3xl': ['48px', '56px'],
    },
    extend: {
      colors: {
        canvas: 'var(--canvas)',
        surface: 'var(--surface)',
        line: 'var(--line)',
        muted: 'var(--muted)',
        ink: 'var(--ink)',
        subtle: 'var(--subtle)',
        primary: 'var(--primary)',
        'primary-ink': 'var(--primary-ink)',
        link: 'var(--link)',
        low: 'var(--low)',
        medium: 'var(--medium)',
        high: 'var(--high)',
      },
      fontFamily: {
        sans: ['"Inter Variable"', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono Variable"', 'ui-monospace', 'monospace'],
      },
      borderRadius: { card: '12px', control: '8px' },
      maxWidth: { content: '1200px' },
      keyframes: { reveal: { from: { opacity: '0', transform: 'translateY(8px)' } } },
      animation: { reveal: 'reveal 200ms ease-out' },
    },
  },
  plugins: [],
};
