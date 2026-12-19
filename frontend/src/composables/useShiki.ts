import { ref, shallowRef } from 'vue'
import type { HighlighterGeneric, BundledLanguage, BundledTheme } from 'shiki'

// ── Supported languages ───────────────────────────────────────────────────────
export const SHIKI_LANGS: BundledLanguage[] = [
  'python', 'javascript', 'typescript', 'vue', 'bash', 'sh',
  'css', 'html', 'xml', 'json', 'yaml', 'toml', 'ini',
  'cpp', 'c', 'rust', 'go', 'java', 'kotlin', 'swift',
  'sql', 'markdown', 'graphql', 'php', 'ruby', 'dockerfile', 'nginx',
]

// ── Available themes (dark / light labelled) ──────────────────────────────────
export interface ThemeOption {
  value: BundledTheme
  label: string
  dark: boolean
}

export const SHIKI_THEMES: ThemeOption[] = [
  { value: 'dark-plus',               label: 'VS Code Dark+',        dark: true  },
  { value: 'light-plus',              label: 'VS Code Light+',       dark: false },
  { value: 'one-dark-pro',            label: 'One Dark Pro',         dark: true  },
  { value: 'one-light',               label: 'One Light',            dark: false },
  { value: 'github-dark',             label: 'GitHub Dark',          dark: true  },
  { value: 'github-light',            label: 'GitHub Light',         dark: false },
  { value: 'github-dark-default',     label: 'GitHub Dark Default',  dark: true  },
  { value: 'dracula',                 label: 'Dracula',              dark: true  },
  { value: 'dracula-soft',            label: 'Dracula Soft',         dark: true  },
  { value: 'tokyo-night',             label: 'Tokyo Night',          dark: true  },
  { value: 'night-owl',               label: 'Night Owl',            dark: true  },
  { value: 'night-owl-light',         label: 'Night Owl Light',      dark: false },
  { value: 'catppuccin-mocha',        label: 'Catppuccin Mocha',     dark: true  },
  { value: 'catppuccin-latte',        label: 'Catppuccin Latte',     dark: false },
  { value: 'nord',                    label: 'Nord',                 dark: true  },
  { value: 'monokai',                 label: 'Monokai',              dark: true  },
  { value: 'material-theme',          label: 'Material Dark',        dark: true  },
  { value: 'material-theme-lighter',  label: 'Material Light',       dark: false },
  { value: 'solarized-dark',          label: 'Solarized Dark',       dark: true  },
  { value: 'solarized-light',         label: 'Solarized Light',      dark: false },
  { value: 'synthwave-84',            label: 'SynthWave \'84',       dark: true  },
  { value: 'gruvbox-dark-medium',     label: 'Gruvbox Dark',         dark: true  },
  { value: 'gruvbox-light-medium',    label: 'Gruvbox Light',        dark: false },
  { value: 'rose-pine',               label: 'Rosé Pine',            dark: true  },
  { value: 'rose-pine-dawn',          label: 'Rosé Pine Dawn',       dark: false },
  { value: 'vitesse-dark',            label: 'Vitesse Dark',         dark: true  },
  { value: 'vitesse-light',           label: 'Vitesse Light',        dark: false },
  { value: 'min-dark',                label: 'Min Dark',             dark: true  },
  { value: 'min-light',               label: 'Min Light',            dark: false },
]

export const DEFAULT_THEME: BundledTheme = 'dark-plus'

// ── Singleton highlighter (created once, reused everywhere) ───────────────────
type H = HighlighterGeneric<BundledLanguage, BundledTheme>

const highlighter = shallowRef<H | null>(null)
const loading = ref(false)
let initPromise: Promise<H> | null = null

async function getHighlighter(): Promise<H> {
  if (highlighter.value) return highlighter.value
  if (initPromise) return initPromise

  loading.value = true
  initPromise = (async () => {
    const { createHighlighter } = await import('shiki')
    const h = await createHighlighter({
      themes: SHIKI_THEMES.map(t => t.value),
      langs: SHIKI_LANGS,
    })
    highlighter.value = h
    loading.value = false
    return h
  })()

  return initPromise
}

// ── Main composable ───────────────────────────────────────────────────────────
export function useShiki() {
  return { getHighlighter, highlighter, loading }
}

// ── Standalone helper — call after getHighlighter() resolves ──────────────────
export function highlight(
  h: H,
  code: string,
  lang: string,
  theme: BundledTheme,
  highlightLines: number[] = [],
): string {
  const safeLang = (SHIKI_LANGS as string[]).includes(lang) ? lang : 'text'

  return h.codeToHtml(code || '', {
    lang: safeLang as BundledLanguage,
    theme,
    transformers: [
      {
        line(node, line) {
          node.properties['data-line'] = line
          if (highlightLines.includes(line)) {
            node.properties['data-highlighted'] = ''
          }
        },
      },
    ],
  })
}
