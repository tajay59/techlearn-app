import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import axios from 'axios'
import { useThemeStore } from './theme'
import { tokenChanges } from '@/utils/cssColour'
import * as fonts from '@/utils/tutorialFonts'

vi.mock('@/utils/tutorialFonts', () => ({ loadFonts: vi.fn() }))

const root = document.documentElement
/** The custom properties written on <html>. */
const written = () =>
  Object.fromEntries(Array.from(root.style).map(name => [name, root.style.getPropertyValue(name)]))

beforeEach(() => {
  setActivePinia(createPinia())
  root.removeAttribute('style')
  vi.mocked(fonts.loadFonts).mockReset()
})

describe('the theme store', () => {
  it('writes the four source tokens and nothing else', () => {
    useThemeStore().inject({
      brand_primary: '#b15a26',
      border_radius: '16px',
      font_family: 'Geist, system-ui, sans-serif',
    })
    expect(written()).toEqual({
      '--brand-light': '#b15a26',
      '--brand-dark': '#d5753b',
      '--brand-radius': '16px',
      '--brand-font': 'Geist, system-ui, sans-serif',
    })
  })

  it('uses the dark colour an admin chose', () => {
    useThemeStore().inject({ brand_primary: '#b15a26', brand_primary_dark: '#e08a52' })
    expect(written()['--brand-dark']).toBe('#e08a52')
  })

  it('leaves the page in light mode', () => {
    // Dark mode comes when every page is ready for it
    const store = useThemeStore()
    store.inject({ brand_primary: '#133250', brand_primary_dark: '#4e93d5' })
    expect(root.dataset.theme).toBeUndefined()
    expect(root.style.colorScheme).toBeFalsy()
  })

  it('tells what measures the tokens to read them again', () => {
    const before = tokenChanges.value
    useThemeStore().inject({ brand_primary: '#133250' })
    expect(tokenChanges.value).toBe(before + 1)
  })

  it('loads a site font other than the default', async () => {
    const store = useThemeStore()
    store.inject({ font_family: 'Geist, system-ui, sans-serif' })
    store.inject({ font_family: '"Source Sans 3", system-ui, sans-serif' })
    await vi.waitFor(() => expect(fonts.loadFonts).toHaveBeenCalledWith(['Source Sans 3']))
    expect(fonts.loadFonts).toHaveBeenCalledTimes(1)
  })

  it('shows a theme without taking it for the saved one', () => {
    const store = useThemeStore()
    store.inject({ brand_primary: '#133250' })
    store.apply({ brand_primary: '#b15a26' })
    expect(written()['--brand-light']).toBe('#b15a26')
    expect(store.theme).toEqual({ brand_primary: '#133250' })
  })

  it('reads a document from the previous release', async () => {
    vi.spyOn(axios, 'get').mockResolvedValue({
      data: {
        brand_primary: '#133250',
        brand_secondary: '#34a853',
        surface_color: '#ffffff',
        font_family: 'Inter',
        border_radius: '8px',
      },
    })
    await useThemeStore().load()
    expect(written()).toEqual({
      '--brand-light': '#133250',
      '--brand-dark': '#4e93d5',
      '--brand-radius': '6px',
      '--brand-font': 'Geist, system-ui, sans-serif',
    })
  })

  it('leaves the stylesheet’s values when the settings cannot be read', async () => {
    vi.spyOn(axios, 'get').mockRejectedValue(new Error('down'))
    const store = useThemeStore()
    await store.load()
    expect(written()).toEqual({})
    expect(store.theme).toBeNull()
  })
})
