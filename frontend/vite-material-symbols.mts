// Serves the Material Symbols icons from TechLearn's own files instead of the
// Iconify API (design brief DD-4), as the module `virtual:material-symbols`:
//
// - `ui`: the icons the interface names, found in src/ at build time, bundled
//   with the app;
// - `chunks`: every other icon in the set, split by the first two letters of its
//   name and loaded when a page shows one. Authors can type any icon name for
//   buttons, timelines and tabs, so the whole set has to be there.
//
// src/utils/icons.ts hands both to Iconify.
import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'
import type { Plugin } from 'vite'

const ID = 'virtual:material-symbols'

interface IconSet {
  prefix: string
  width?: number
  height?: number
  icons: Record<string, unknown>
  aliases?: Record<string, { parent: string }>
}

const chunkKey = (name: string) => name.slice(0, 2)

export default function materialSymbols(srcDir: string): Plugin {
  let set: IconSet | undefined
  const iconSet = (): IconSet =>
    (set ??= JSON.parse(
      fs.readFileSync(
        createRequire(import.meta.url).resolve('@iconify-json/material-symbols/icons.json'),
        'utf8',
      ),
    ))
  const names = () => [...Object.keys(iconSet().icons), ...Object.keys(iconSet().aliases ?? {})]

  // The icons named, with the icons their aliases point to.
  const subset = (wanted: Iterable<string>) => {
    const { prefix, width, height, icons, aliases = {} } = iconSet()
    const out: Required<IconSet> = {
      prefix,
      width: width ?? 24,
      height: height ?? 24,
      icons: {},
      aliases: {},
    }
    const add = (name: string, depth = 0): void => {
      if (icons[name]) out.icons[name] = icons[name]
      else if (aliases[name] && depth < 5) {
        out.aliases[name] = aliases[name]
        add(aliases[name].parent, depth + 1)
      }
    }
    for (const name of wanted) add(name)
    return out
  }

  // Every quoted word in src/ that is an icon's name, written with _ or -.
  // Generous on purpose: a few extra icons cost little, a missing one costs a
  // request for its chunk.
  const interfaceNames = () => {
    const found = new Set<string>()
    const walk = (dir: string): void => {
      for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
        const file = path.join(dir, entry.name)
        if (entry.isDirectory()) walk(file)
        else if (/\.(vue|ts)$/.test(entry.name)) {
          const text = fs.readFileSync(file, 'utf8')
          for (const m of text.matchAll(
            /(?:material-symbols:|['"`])([a-z0-9]+(?:[_-][a-z0-9]+)*)(?=['"`])/g,
          ))
            found.add(m[1].replace(/_/g, '-'))
        }
      }
    }
    walk(srcDir)
    const known = iconSet()
    return [...found].filter(n => known.icons[n] || known.aliases?.[n])
  }

  return {
    name: 'material-symbols',
    resolveId(id) {
      if (id === ID || id.startsWith(`${ID}/`)) return `\0${id}`
    },
    load(id) {
      if (!id.startsWith(`\0${ID}`)) return
      const rest = id.slice(1 + ID.length)
      if (rest === '') {
        const keys = [...new Set(names().map(chunkKey))].sort()
        return [
          `export const ui = ${JSON.stringify(subset(interfaceNames()))}`,
          'export const chunks = {',
          ...keys.map(
            k => `  ${JSON.stringify(k)}: () => import(${JSON.stringify(`${ID}/${k}`)}),`,
          ),
          '}',
        ].join('\n')
      }
      const key = rest.slice(1)
      return `export default ${JSON.stringify(subset(names().filter(n => chunkKey(n) === key)))}`
    },
  }
}
