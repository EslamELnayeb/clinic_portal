/** Colours come from CSS variables in src/theme/tokens.css so the 2Care brand palette
 *  can be swapped in one place (and shared with the public website). */
const v = (name) => `rgb(var(--${name}) / <alpha-value>)`

export default {
  content: ['./index.html', './src/**/*.{vue,js}'],
  theme: {
    extend: {
      colors: {
        brand: { 50: v('brand-50'), 100: v('brand-100'), 500: v('brand-500'), 600: v('brand-600'), 700: v('brand-700'), 900: v('brand-900') },
        accent: { 400: v('accent-400'), 500: v('accent-500') },
        ink: v('ink'),
        cta: { DEFAULT: v('cta'), hover: v('cta-hover') },
        muted: v('muted'),
        surface: v('surface'),
        canvas: v('canvas'),
        line: v('line'),
      },
      fontFamily: {
        sans: ['Tajawal', 'system-ui', 'sans-serif'],
        display: ['Comfortaa', 'Tajawal', 'sans-serif'],
      },
      borderRadius: { xl2: '1.5rem', '3xl2': '2rem' },
      boxShadow: { soft: '0 14px 30px -22px rgba(14,34,56,.35)', lift: '0 30px 60px -30px rgba(14,34,56,.28)' },
      keyframes: {
        pop: { '0%': { transform: 'scale(.92)' }, '60%': { transform: 'scale(1.04)' }, '100%': { transform: 'scale(1)' } },
        pulseRing: { '0%': { boxShadow: '0 0 0 0 rgb(var(--brand-500) / .45)' }, '100%': { boxShadow: '0 0 0 14px rgb(var(--brand-500) / 0)' } },
        rise: { '0%': { opacity: 0, transform: 'translateY(8px)' }, '100%': { opacity: 1, transform: 'none' } },
      },
      animation: {
        pop: 'pop .28s ease-out',
        'pulse-ring': 'pulseRing 1.4s ease-out 2',
        rise: 'rise .35s ease-out both',
      },
    },
  },
  plugins: [],
}
