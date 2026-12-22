import { describe, expect, it, vi } from 'vitest'

// The theme as plugins/vuetifyTheme.ts gives it, from the design tokens.
vi.mock('vuetify', () => ({
  useTheme: () => ({
    current: {
      value: {
        colors: {
          primary: '#133250',
          success: '#1b7a48',
          warning: '#9a5700',
          error: '#c0262d',
          info: '#1f5fcc',
          surface: '#ffffff',
        },
      },
    },
  }),
}))

const { useThemeColour } = await import('./useThemeColour')
const colour = useThemeColour()

describe('useThemeColour', () => {
  it('gives the theme colour for theme names and the danger alias', () => {
    expect(colour('primary')).toBe('#133250')
    expect(colour('warning')).toBe('#9a5700')
    expect(colour('danger')).toBe('#c0262d')
    expect(colour('error')).toBe('#c0262d')
    expect(colour(' Success ')).toBe('#1b7a48')
  })

  it('keeps a CSS colour name the author typed, as a value Vuetify styles', () => {
    expect(colour('red')).toBe('#ff0000')
    expect(colour('Grey')).toBe('#808080')
    expect(colour('rebeccapurple')).toBe('#663399')
  })

  it('keeps transparent instead of swapping in the fallback', () => {
    expect(colour('transparent', 'var(--b-border-2)')).toBe('#00000000')
    expect(colour('transparent')).toBe('#00000000')
  })

  it('passes colour values through', () => {
    expect(colour('#b15a26')).toBe('#b15a26')
    expect(colour('rgba(0,0,0,0.1)')).toBe('rgba(0,0,0,0.1)')
    expect(colour('var(--b-sky)')).toBe('var(--b-sky)')
    expect(colour('oklch(0.85 0.1 200)')).toBe('oklch(0.85 0.1 200)')
  })

  it('gives the fallback for empty values and values that are not colours', () => {
    expect(colour('')).toBe('#133250')
    expect(colour(undefined)).toBe('#133250')
    expect(colour('   ')).toBe('#133250')
    expect(colour('nonsense')).toBe('#133250')
    expect(colour('inherit')).toBe('#133250')
    expect(colour('currentColor')).toBe('#133250')
    // Vuetify's palette names aren't built into this app, nor CSS colours
    expect(colour('grey-lighten-2')).toBe('#133250')
    expect(colour('nonsense', 'var(--b-border-2)')).toBe('var(--b-border-2)')
  })

  it('gives the fallback, without throwing, for names found on Object.prototype', () => {
    for (const key of ['constructor', '__proto__', 'toString', 'hasOwnProperty', 'valueOf']) {
      expect(colour(key), key).toBe('#133250')
      expect(colour(key, 'var(--b-border-2)'), key).toBe('var(--b-border-2)')
    }
  })
})
