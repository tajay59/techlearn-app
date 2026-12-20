// Fonts that authors can choose for a tutorial. They come from Google Fonts, so
// a page asks for them only when its tutorial uses them; the interface fonts and
// Fira Code are served by TechLearn itself (assets/fonts.css).

// Family -> the weights to ask for; '' means the single weight the font has
const FAMILIES: Record<string, string> = {
  Aleo: 'wght@400;700',
  'Alex Brush': '',
  Almendra: 'wght@400;700',
  Anton: '',
  Arvo: 'wght@400;700',
  Barlow: 'wght@400;600;700',
  Baskervville: '',
  'Bebas Neue': '',
  Cabin: 'wght@400;700',
  Calistoga: '',
  Caveat: 'wght@400;700',
  Comfortaa: 'wght@400;700',
  'Crimson Pro': 'wght@400;600;700',
  'DM Sans': 'wght@400;500;700',
  'Dancing Script': 'wght@400;700',
  'EB Garamond': 'wght@400;700',
  Elsie: 'wght@400;900',
  Exo: 'wght@400;600;700',
  Fraunces: 'wght@400;700',
  'Great Vibes': '',
  Hind: 'wght@400;600',
  'IBM Plex Sans': 'wght@400;500;700',
  Inter: 'wght@400;500;600;700',
  'Jim Nightshade': '',
  Jost: 'wght@400;500;700',
  Lato: 'wght@400;700',
  'Libre Baskerville': 'wght@400;700',
  'Libre Caslon Display': '',
  'Libre Caslon Text': 'wght@400;700',
  'Libre Franklin': 'wght@400;600;700',
  Lora: 'wght@400;700',
  MedievalSharp: '',
  Merriweather: 'wght@400;700',
  Montserrat: 'wght@400;500;600;700',
  Mulish: 'wght@400;700',
  Nunito: 'wght@400;600;700',
  'Open Sans': 'wght@400;600;700',
  Orbitron: 'wght@400;600;700',
  Pacifico: '',
  'Patrick Hand': '',
  'Pirata One': '',
  'Playfair Display': 'wght@400;700',
  'Plus Jakarta Sans': 'wght@400;600;700',
  Poppins: 'wght@400;600;700',
  'Public Sans': 'wght@400;600;700',
  Questrial: '',
  Raleway: 'wght@400;600;700',
  Roboto: 'wght@400;500;700',
  'Roboto Slab': 'wght@400;700',
  Rokkitt: 'wght@400;700',
  Rubik: 'wght@400;500;700',
  Saira: 'wght@400;600;700',
  'Source Code Pro': 'wght@400;500;700',
  'Source Sans 3': 'wght@400;600;700',
  'Source Serif 4': 'wght@400;700',
  'Space Grotesk': 'wght@400;500;700',
  'Ubuntu Mono': 'wght@400;700',
  UnifrakturCook: 'wght@700',
  Vollkorn: 'wght@400;700',
  'Zilla Slab': 'wght@400;700',
}

const requested = new Set<string>()

export function loadFonts(names: Iterable<string>): void {
  const wanted = [...new Set(names)].filter(n => n in FAMILIES && !requested.has(n))
  if (!wanted.length) return
  const query = wanted.map((n) => {
    requested.add(n)
    return `family=${n.replace(/ /g, '+')}${FAMILIES[n] ? `:${FAMILIES[n]}` : ''}`
  })
  const link = document.createElement('link')
  link.rel = 'stylesheet'
  link.href = `https://fonts.googleapis.com/css2?${query.join('&')}&display=swap`
  document.head.append(link)
}

/** Every font, for the pages where an author or admin picks one. */
export function loadAllFonts(): void {
  loadFonts(Object.keys(FAMILIES))
}

/** The fonts named anywhere in a tutorial: its theme, its blocks, inline HTML. */
export function loadFontsIn(...data: unknown[]): void {
  const found = new Set<string>()
  const firstFamily = (stack: string) => stack.split(',')[0].replace(/&quot;|["']/g, '').trim()
  const walk = (value: unknown): void => {
    if (typeof value === 'string') {
      if (value.length < 100) found.add(firstFamily(value))
      for (const m of value.matchAll(/font-family:\s*((?:&quot;|[^;<>])+)/gi)) found.add(firstFamily(m[1]))
    } else if (value && typeof value === 'object') {
      Object.values(value).forEach(walk)
    }
  }
  data.forEach(walk)
  loadFonts(found)
}
