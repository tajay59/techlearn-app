import { defineStore } from 'pinia'
import { ref } from 'vue'
import axios from 'axios'
import type { ThemeConfig } from '@/types/theme'
import { DEFAULT_FONT, deriveDark, readTheme } from '@/utils/brandTheme'
import { tokenChanges } from '@/utils/cssColour'

export const useThemeStore = defineStore('theme', () => {
  /** The site's theme as settings-svc stores it; null until it has loaded. */
  const theme = ref<Partial<ThemeConfig> | null>(null)

  /**
   * Shows a theme on this page. Only the source tokens are written: the
   * stylesheet makes the rest from them, per mode (assets/main.css; design
   * brief 3.1).
   */
  function apply(t: Partial<ThemeConfig>): void {
    const { light, ownDark, radius, font } = readTheme(t)
    const style = document.documentElement.style
    style.setProperty('--brand-light', light)
    style.setProperty('--brand-dark', ownDark ?? deriveDark(light))
    style.setProperty('--brand-radius', `${radius}px`)
    style.setProperty('--brand-font', font.family)
    // The default font is in every page's styles; the others load when chosen
    if (font !== DEFAULT_FONT)
      import('@/utils/tutorialFonts').then(m => m.loadFonts([font.name])).catch(() => {})
    // What copies the tokens (Vuetify's themes, charts, measured text colours)
    // reads them again
    tokenChanges.value++
  }

  function inject(t: Partial<ThemeConfig>): void {
    apply(t)
    theme.value = t
  }

  async function load(): Promise<void> {
    try {
      const res = await axios.get<ThemeConfig>('/api/v1/settings/theme')
      inject(res.data)
    } catch {
      // Fall back to CSS defaults defined in main.css
    }
  }

  return { theme, load, inject, apply }
})
