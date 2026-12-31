// Fonts that authors can choose for a tutorial. TechLearn serves them itself
// (design brief DD-4), like the interface fonts and Fira Code (assets/fonts.css):
// each family has a stylesheet in assets/tutorial-fonts/, written by
// `npm run tutorial-fonts` from its @fontsource package, and a page loads it only
// when its tutorial uses the family. After changing this list, add or remove the
// @fontsource package and run `npm run tutorial-fonts`.

// Family -> the weights to ask for; '' means the single weight the font has.
// The fonts an admin may choose for the site (SITE_FONTS in utils/brandTheme.ts)
// have the interface's four weights.
const FAMILIES: Record<string, string> = {
  'Crimson Pro': 'wght@400;600;700',
  'DM Sans': 'wght@400;500;700',
  'IBM Plex Sans': 'wght@400;500;600;700',
  Inter: 'wght@400;500;600;700',
  Lato: 'wght@400;700',
  'Libre Baskerville': 'wght@400;700',
  Lora: 'wght@400;700',
  Merriweather: 'wght@400;700',
  Montserrat: 'wght@400;500;600;700',
  Nunito: 'wght@400;600;700',
  'Open Sans': 'wght@400;600;700',
  Poppins: 'wght@400;600;700',
  'Public Sans': 'wght@400;500;600;700',
  Roboto: 'wght@400;500;700',
  'Roboto Slab': 'wght@400;700',
  'Source Code Pro': 'wght@400;500;700',
  'Source Sans 3': 'wght@400;500;600;700',
  'Source Serif 4': 'wght@400;700',
  'Space Grotesk': 'wght@400;500;700',
  'Ubuntu Mono': 'wght@400;700',
  'Zilla Slab': 'wght@400;700',
}

/** What the font pickers offer (design brief 3.5). Geist, JetBrains Mono and Fira
 *  Code come with the interface, and Georgia and Courier New with the reader's
 *  computer, so FAMILIES has none of them. */
export const FONT_OPTIONS = [
  { label: 'Inherit', value: '' },
  { label: 'Courier New', value: "'Courier New', monospace" },
  { label: 'Crimson Pro', value: "'Crimson Pro', serif" },
  { label: 'DM Sans', value: "'DM Sans', sans-serif" },
  { label: 'Fira Code', value: "'Fira Code', monospace" },
  { label: 'Geist', value: 'Geist, sans-serif' },
  { label: 'Georgia', value: 'Georgia, serif' },
  { label: 'IBM Plex Sans', value: "'IBM Plex Sans', sans-serif" },
  { label: 'Inter', value: 'Inter, sans-serif' },
  { label: 'JetBrains Mono', value: "'JetBrains Mono', monospace" },
  { label: 'Lato', value: 'Lato, sans-serif' },
  { label: 'Libre Baskerville', value: "'Libre Baskerville', serif" },
  { label: 'Lora', value: 'Lora, serif' },
  { label: 'Merriweather', value: 'Merriweather, serif' },
  { label: 'Montserrat', value: 'Montserrat, sans-serif' },
  { label: 'Nunito', value: 'Nunito, sans-serif' },
  { label: 'Open Sans', value: "'Open Sans', sans-serif" },
  { label: 'Poppins', value: 'Poppins, sans-serif' },
  { label: 'Public Sans', value: "'Public Sans', sans-serif" },
  { label: 'Roboto', value: 'Roboto, sans-serif' },
  { label: 'Roboto Slab', value: "'Roboto Slab', serif" },
  { label: 'Source Code Pro', value: "'Source Code Pro', monospace" },
  { label: 'Source Sans 3', value: "'Source Sans 3', sans-serif" },
  { label: 'Source Serif 4', value: "'Source Serif 4', serif" },
  { label: 'Space Grotesk', value: "'Space Grotesk', sans-serif" },
  { label: 'Ubuntu Mono', value: "'Ubuntu Mono', monospace" },
  { label: 'Zilla Slab', value: "'Zilla Slab', serif" },
]

const OFFERED = new Set(FONT_OPTIONS.map(f => f.label))
// What a stack may start with that is no font to choose
const NOT_A_FONT =
  /^(var\(.*|inherit|initial|unset|serif|sans-serif|monospace|cursive|fantasy|system-ui|ui-[a-z-]+)$/

/** The first family of a CSS font stack, as its plain name. */
export const fontName = (stack: string) =>
  stack
    .split(',')[0]
    .replace(/&quot;|["']/g, '')
    .trim()

/** The font a stack asks for, if TechLearn no longer offers it. Readers get the
 *  stack's next family, usually a generic one such as serif. */
export function droppedFont(stack: unknown): string | null {
  if (typeof stack !== 'string') return null
  const name = fontName(stack)
  return !name || OFFERED.has(name) || NOT_A_FONT.test(name) ? null : name
}

/** The fonts no longer offered that a block's settings ask for. */
export function droppedFontsIn(settings: unknown): string[] {
  const found = new Set<string>()
  const walk = (value: unknown): void => {
    if (!value || typeof value !== 'object') return
    for (const [key, inner] of Object.entries(value)) {
      const name = key === 'fontFamily' ? droppedFont(inner) : null
      if (name) found.add(name)
      walk(inner)
    }
  }
  walk(settings)
  return [...found]
}

const SHEETS = import.meta.glob('../assets/tutorial-fonts/*.css')
const requested = new Set<string>()

export function loadFonts(names: Iterable<string>): void {
  for (const name of new Set(names)) {
    if (!(name in FAMILIES) || requested.has(name)) continue
    const load = SHEETS[`../assets/tutorial-fonts/${name.toLowerCase().replace(/ /g, '-')}.css`]
    if (!load) continue
    requested.add(name)
    // A failed load (a deploy replaced the files, the network dropped) leaves the
    // fallback font, and the next call tries again.
    load().catch(() => requested.delete(name))
  }
}

/** Every font, for the pages where an author or admin picks one. */
export function loadAllFonts(): void {
  loadFonts(Object.keys(FAMILIES))
}

/** The fonts named anywhere in a tutorial: its theme, its blocks, inline HTML. */
export function loadFontsIn(...data: unknown[]): void {
  const found = new Set<string>()
  const walk = (value: unknown): void => {
    if (typeof value === 'string') {
      if (value.length < 100) found.add(fontName(value))
      for (const m of value.matchAll(/font-family:\s*((?:&quot;|[^;<>])+)/gi))
        found.add(fontName(m[1]))
    } else if (value && typeof value === 'object') {
      Object.values(value).forEach(walk)
    }
  }
  data.forEach(walk)
  loadFonts(found)
}
