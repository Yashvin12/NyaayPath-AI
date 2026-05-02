/** @type {import('tailwindcss').Config} */
/*
 * NyaayPath Tailwind Config v3.0
 * SKILL: design_system.skill → all tokens mapped to Tailwind utilities
 *
 * NOTE: Tailwind is not yet installed in this project.
 * To activate: npm install -D tailwindcss postcss autoprefixer && npx tailwindcss init -p
 *
 * COLOR SEMANTICS (STRICT — do not mix randomly):
 *   primary.*      → buttons, links, active states, brand moments
 *   charcoal.*     → headings and body text (NEVER pure black)
 *   cream.*        → page backgrounds and section surfaces
 *   slate-ui.*     → muted UI chrome (borders, separators)
 *   white          → elevated card surfaces
 */

module.exports = {
  content: ['./src/**/*.{js,jsx,ts,tsx}', './index.html'],

  theme: {
    extend: {

      /* ── COLORS ─────────────────────────────────────────── */
      colors: {
        /*
         * primary → #6366F1 Electric Indigo
         * Usage: bg-primary, text-primary, border-primary, hover:bg-primary-dark
         */
        primary: {
          DEFAULT:  '#6366F1',   /* main brand / button bg */
          dark:     '#4F46E5',   /* hover state */
          darker:   '#4338CA',   /* active / pressed */
          light:    '#818CF8',   /* light accent */
          lighter:  '#A5B4FC',   /* very light, decorative */
          subtle:   'rgba(99, 102, 241, 0.1)',   /* bg tint on cards */
          ghost:    'rgba(99, 102, 241, 0.05)',  /* ghost button hover bg */
        },

        /*
         * text → Zinc 50 to Zinc 500
         */
        charcoal: {
          DEFAULT:  '#FAFAFA',   /* primary body text, headings */
          muted:    '#A1A1AA',   /* secondary / supporting copy */
          subtle:   '#71717A',   /* placeholder, disabled */
        },

        /*
         * cream (legacy name) → Dark Mode Zinc Backgrounds
         * Usage: bg-cream (page), bg-cream-subtle (nested sections)
         */
        cream: {
          DEFAULT:  '#09090B',   /* primary page background — Zinc 950 */
          subtle:   '#000000',   /* deeper black for alternating sections */
          elevated: '#18181B',   /* card surface (elevated above bg) */
        },

        /*
         * slate-ui → Glassy Borders
         * Usage: border-slate-ui (separators), bg-slate-ui-light
         */
        'slate-ui': {
          DEFAULT:  'rgba(255, 255, 255, 0.1)',   /* borders, dividers */
          medium:   'rgba(255, 255, 255, 0.2)',   /* slightly stronger border */
          strong:   'rgba(255, 255, 255, 0.3)',   /* focused/active border */
        },

        /* ── Semantic (vibrant for dark mode) ── */
        semantic: {
          success: '#22C55E',
          warning: '#F59E0B',
          danger:  '#EF4444',
          info:    '#3B82F6',
        },
      },

      /* ── TYPOGRAPHY ────────────────────────────────────── */
      fontFamily: {
        display: ['"Playfair Display"', 'Georgia', 'serif'],   /* cinematic hero heading only */
        body:    ['"Source Sans 3"', 'sans-serif'],             /* paragraph text */
        ui:      ['"DM Sans"', 'sans-serif'],                   /* UI labels, buttons, nav */
        mono:    ['"JetBrains Mono"', 'monospace'],
      },

      fontSize: {
        'xs':   ['0.75rem',   { lineHeight: '1rem' }],
        'sm':   ['0.875rem',  { lineHeight: '1.25rem' }],
        'base': ['1rem',      { lineHeight: '1.7' }],          /* body default 1.7 */
        'lg':   ['1.125rem',  { lineHeight: '1.6' }],
        'xl':   ['1.25rem',   { lineHeight: '1.5' }],
        '2xl':  ['1.5rem',    { lineHeight: '1.35' }],
        '3xl':  ['1.875rem',  { lineHeight: '1.25' }],
        '4xl':  ['2.25rem',   { lineHeight: '1.2' }],
        '5xl':  ['3rem',      { lineHeight: '1.1' }],
        '6xl':  ['3.75rem',   { lineHeight: '1.06' }],
        '7xl':  ['4.5rem',    { lineHeight: '1.04' }],
        '8xl':  ['5.5rem',    { lineHeight: '1.02' }],
      },

      letterSpacing: {
        'tight-xl': '-0.03em',
        'tight-lg': '-0.025em',
        'tight':    '-0.02em',
        'normal':   '0em',
        'label':    '0.04em',   /* uppercase labels */
        'body':     '0.01em',
      },

      /* ── SPACING (4px grid) ────────────────────────────── */
      spacing: {
        '18': '4.5rem',
        '22': '5.5rem',
        '26': '6.5rem',
        '30': '7.5rem',
      },

      /* ── BORDER RADIUS ─────────────────────────────────── */
      borderRadius: {
        'sm':   '6px',
        'md':   '8px',    /* inputs */
        'lg':   '12px',   /* cards */
        'xl':   '16px',
        '2xl':  '24px',
        'btn':  '10px',   /* primary button */
        'full': '9999px', /* pills */
      },

      /* ── SHADOWS (Deep black opacity) ──────────── */
      boxShadow: {
        'xs':       '0 1px 2px rgba(0, 0, 0, 0.4)',
        'sm':       '0 1px 4px rgba(0, 0, 0, 0.5)',
        'md':       '0 4px 12px rgba(0, 0, 0, 0.6)',
        'lg':       '0 8px 24px rgba(0, 0, 0, 0.8)',
        'xl':       '0 16px 48px rgba(0, 0, 0, 0.9)',
        'btn':      '0 2px 8px rgba(99, 102, 241, 0.4)',
        'btn-hover':'0 4px 16px rgba(99, 102, 241, 0.6)',
        'focus':    '0 0 0 3px rgba(99, 102, 241, 0.4)',
      },

      /* ── TRANSITIONS ───────────────────────────────────── */
      transitionDuration: {
        'fast':   '150ms',
        'normal': '200ms',
        'slow':   '300ms',
      },
      transitionTimingFunction: {
        'out-spring': 'cubic-bezier(0.16, 1, 0.3, 1)',
        'in-out':     'cubic-bezier(0.65, 0, 0.35, 1)',
      },

      /* ── MAX WIDTH ─────────────────────────────────────── */
      maxWidth: {
        'content': '1200px',
        'prose-sm': '52ch',
        'prose':    '68ch',
        'prose-lg': '80ch',
      },
    },
  },

  plugins: [],
}

/*
 * ══════════════════════════════════════════
 * TAILWIND UTILITY QUICK-REFERENCE
 * (Apply these classes across all components)
 * ══════════════════════════════════════════
 *
 * TEXT COLORS (always use these — never text-black):
 *   text-charcoal          → #4A4A4A  — body, headings
 *   text-charcoal-muted    → #717171  — secondary copy
 *   text-charcoal-subtle   → #9A9A9A  — placeholders, disabled
 *   text-primary           → #6D8196  — links, active nav items
 *   text-white             → #FFFFFF  — on dark/primary bg
 *
 * BACKGROUNDS:
 *   bg-cream               → #FFFFE3  — page base
 *   bg-cream-subtle        → #F9F9E8  — alternating sections
 *   bg-cream-elevated      → #FFFFFF  — cards
 *   bg-primary             → #6D8196  — primary button
 *   bg-primary-dark        → #5A6E82  — button hover
 *   bg-primary-ghost       → #F2F5F8  — ghost button hover
 *
 * BORDERS:
 *   border-slate-ui        → #CBCBCB  — separators
 *   border-primary         → #6D8196  — focus state
 *   border-charcoal-subtle → #9A9A9A  — medium emphasis
 *
 * BUTTON RECIPE:
 *   Primary:   bg-primary text-white rounded-btn shadow-btn
 *              hover:bg-primary-dark hover:shadow-btn-hover hover:-translate-y-px
 *   Secondary: bg-transparent text-charcoal border border-slate-ui rounded-btn
 *              hover:bg-primary-ghost hover:border-primary-light
 */
