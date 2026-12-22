// Material Symbols from TechLearn's own files, never from the Iconify API
// (design brief DD-4; vite-material-symbols.mts builds them). The interface's
// icons are bundled; any other name an author types loads the chunk of the set
// it is in.
import { addCollection, setCustomIconsLoader, type IconifyJSON } from '@iconify/vue'
import { ui, chunks } from 'virtual:material-symbols'

export function useLocalIcons(): void {
  addCollection(ui)
  setCustomIconsLoader(async names => {
    const keys = [...new Set(names.map(name => name.slice(0, 2)))]
    const parts = await Promise.all(
      keys.map(key =>
        chunks[key]?.()
          .then(m => m.default)
          .catch(() => null),
      ),
    )
    const merged: IconifyJSON = {
      prefix: ui.prefix,
      width: ui.width,
      height: ui.height,
      icons: {},
      aliases: {},
    }
    for (const part of parts) {
      if (!part) continue
      Object.assign(merged.icons, part.icons)
      Object.assign(merged.aliases!, part.aliases)
    }
    return Object.keys(merged.icons).length ? merged : null
  }, 'material-symbols')
}
