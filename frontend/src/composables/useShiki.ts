import type { HighlighterGeneric, BundledLanguage, BundledTheme } from 'shiki'

// ── Supported languages ───────────────────────────────────────────────────────
export const SHIKI_LANGS: BundledLanguage[] = [
  'python',
  'javascript',
  'typescript',
  'vue',
  'bash',
  'sh',
  'css',
  'html',
  'xml',
  'json',
  'yaml',
  'toml',
  'ini',
  'cpp',
  'c',
  'rust',
  'go',
  'java',
  'kotlin',
  'swift',
  'sql',
  'markdown',
  'graphql',
  'php',
  'ruby',
  'dockerfile',
  'nginx',
]

// ── Available themes (dark / light labelled) ──────────────────────────────────
export interface ThemeOption {
  value: BundledTheme
  label: string
  dark: boolean
}

export const SHIKI_THEMES: ThemeOption[] = [
  { value: 'dark-plus', label: 'VS Code Dark+', dark: true },
  { value: 'light-plus', label: 'VS Code Light+', dark: false },
  { value: 'one-dark-pro', label: 'One Dark Pro', dark: true },
  { value: 'one-light', label: 'One Light', dark: false },
  { value: 'github-dark', label: 'GitHub Dark', dark: true },
  { value: 'github-light', label: 'GitHub Light', dark: false },
  { value: 'github-dark-default', label: 'GitHub Dark Default', dark: true },
  { value: 'dracula', label: 'Dracula', dark: true },
  { value: 'dracula-soft', label: 'Dracula Soft', dark: true },
  { value: 'tokyo-night', label: 'Tokyo Night', dark: true },
  { value: 'night-owl', label: 'Night Owl', dark: true },
  { value: 'night-owl-light', label: 'Night Owl Light', dark: false },
  { value: 'catppuccin-mocha', label: 'Catppuccin Mocha', dark: true },
  { value: 'catppuccin-latte', label: 'Catppuccin Latte', dark: false },
  { value: 'nord', label: 'Nord', dark: true },
  { value: 'monokai', label: 'Monokai', dark: true },
  { value: 'material-theme', label: 'Material Dark', dark: true },
  { value: 'material-theme-lighter', label: 'Material Light', dark: false },
  { value: 'solarized-dark', label: 'Solarized Dark', dark: true },
  { value: 'solarized-light', label: 'Solarized Light', dark: false },
  { value: 'synthwave-84', label: "SynthWave '84", dark: true },
  { value: 'gruvbox-dark-medium', label: 'Gruvbox Dark', dark: true },
  { value: 'gruvbox-light-medium', label: 'Gruvbox Light', dark: false },
  { value: 'rose-pine', label: 'Rosé Pine', dark: true },
  { value: 'rose-pine-dawn', label: 'Rosé Pine Dawn', dark: false },
  { value: 'vitesse-dark', label: 'Vitesse Dark', dark: true },
  { value: 'vitesse-light', label: 'Vitesse Light', dark: false },
  { value: 'min-dark', label: 'Min Dark', dark: true },
  { value: 'min-light', label: 'Min Light', dark: false },
]

export const DEFAULT_THEME: BundledTheme = 'dark-plus'

// ── One highlighter, which fetches a language or theme when a block needs it ───
type H = HighlighterGeneric<BundledLanguage, BundledTheme>

let highlighter: Promise<H> | null = null

function getHighlighter(): Promise<H> {
  highlighter ??= import('shiki')
    .then(shiki => shiki.createHighlighter({ themes: [], langs: [] }))
    .catch(err => {
      highlighter = null // the next block tries again
      throw err
    })
  return highlighter
}

const isLang = (lang: string): lang is BundledLanguage => (SHIKI_LANGS as string[]).includes(lang)

function languagesIn(code: string, lang: string): BundledLanguage[] {
  // Markdown colours the code in its fences by their own languages
  const fenced = lang === 'markdown' ? [...code.matchAll(/^\s*```(\w+)/gm)].map(m => m[1]) : []
  return [lang, ...fenced].filter(isLang)
}

const ESCAPED: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;' }

/** The code without colours, in the same elements as Shiki's. */
function plain(code: string, highlightLines: number[], dark: boolean): string {
  const colours = dark ? '#1e1e1e;color:#d4d4d4' : '#ffffff;color:#1f2937'
  const lines = code.split(/\r?\n/).map((text, i) => {
    const mark = highlightLines.includes(i + 1) ? ' data-highlighted=""' : ''
    const safe = text.replace(/[&<>]/g, c => ESCAPED[c])
    return `<span class="line" data-line="${i + 1}"${mark}>${safe}</span>`
  })
  return `<pre class="shiki" style="background-color:${colours}" tabindex="0"><code>${lines.join('\n')}</code></pre>`
}

/** The code as coloured HTML; without colours if they can't be fetched. */
export async function highlightCode(
  code: string,
  lang: string,
  theme: string,
  highlightLines: number[] = [],
): Promise<string> {
  const known = SHIKI_THEMES.find(t => t.value === theme) ?? SHIKI_THEMES[0]
  try {
    const h = await getHighlighter()
    await Promise.all([h.loadTheme(known.value), h.loadLanguage(...languagesIn(code, lang))])
    return h.codeToHtml(code, {
      lang: isLang(lang) ? lang : 'text',
      theme: known.value,
      transformers: [
        {
          line(node, line) {
            node.properties['data-line'] = line
            if (highlightLines.includes(line)) node.properties['data-highlighted'] = ''
          },
        },
      ],
    })
  } catch {
    return plain(code, highlightLines, known.dark)
  }
}
