import { defineStore } from 'pinia'
import { ref } from 'vue'
import axios from 'axios'
import type { ThemeConfig } from '@/types/theme'
import { tokenChanges } from '@/utils/cssColour'

const CSS_VAR_MAP: Partial<Record<keyof ThemeConfig, string>> = {
  brand_primary:   '--brand-primary',
  brand_secondary: '--brand-secondary',
  brand_accent:    '--brand-accent',
  background:      '--background',
  surface:         '--surface',
  text_primary:    '--text-primary',
  text_secondary:  '--text-secondary',
  font_family:     '--font-family',
  border_radius:   '--border-radius',
  hero_bg:         '--hero-bg',
  code_theme:      '--code-theme',
  // border_radius_px and font_key are not CSS vars — handled separately
}

export const useThemeStore = defineStore('theme', () => {
  const theme = ref<ThemeConfig | null>(null)

  function inject(t: ThemeConfig): void {
    const root = document.documentElement
    for (const [key, cssVar] of Object.entries(CSS_VAR_MAP)) {
      const value = t[key as keyof ThemeConfig]
      if (value) root.style.setProperty(cssVar, String(value))
    }
    // Text colours measured against the tokens (utils/cssColour.ts) are chosen again
    tokenChanges.value++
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

  return { theme, load, inject }
})
