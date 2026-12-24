import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { componentDefaults, themeColours, tokenColours } from './vuetifyTheme'

// happy-dom doesn't let elements inherit custom properties, hence the div
const sheet = document.createElement('style')
beforeEach(() => {
  sheet.textContent = `
    :root, div { --brand-primary: #133250; --brand-on: #ffffff; --b-card: #ffffff; --b-ink: #0e1116; }
    [data-theme='dark'] { --brand-primary: #4e93d5; --brand-on: #0e1116; --b-card: #161a21; --b-ink: #e8ebf0; }`
  document.head.append(sheet)
})
afterEach(() => sheet.remove())

describe('Vuetify’s themes', () => {
  it('take both modes from the design tokens', () => {
    const { light, dark } = themeColours()
    expect(light).toMatchObject({
      primary: '#133250',
      'on-primary': '#ffffff',
      surface: '#ffffff',
    })
    expect(dark).toMatchObject({ primary: '#4e93d5', 'on-primary': '#0e1116', surface: '#161a21' })
  })

  it('leave nothing behind on the page, and the page in light mode', () => {
    const before = document.documentElement.outerHTML
    themeColours()
    expect(document.documentElement.outerHTML).toBe(before)
  })

  it('leave out a token Vuetify could not read, so Vuetify keeps its own', () => {
    sheet.textContent = ':root, div { --brand-primary: oklch(0.3 0.1 250); --b-card: #fff; }'
    expect(tokenColours()).toEqual({ surface: '#fff', 'on-surface-variant': '#fff' })
  })
})

describe('Vuetify’s components', () => {
  it('have the site’s corners, not Vuetify’s own', () => {
    for (const name of ['VBtn', 'VCard', 'VTextField', 'VSelect', 'VAlert'] as const)
      expect(componentDefaults[name].rounded, name).toBe('brand')
    expect(componentDefaults.VChip.rounded).toBe('chip')
  })
})
