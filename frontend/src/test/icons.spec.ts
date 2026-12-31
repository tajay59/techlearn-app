// One icon set (design brief 3.7): every icon the interface names is in the
// bundled Material Symbols, and no other icon system comes back.
// @vitest-environment node
/// <reference types="node" />
import fs from 'node:fs'
import { createRequire } from 'node:module'
import path from 'node:path'
import { describe, expect, it } from 'vitest'
import { aliases } from '../plugins/vuetifyIcons'

const set = createRequire(import.meta.url)('@iconify-json/material-symbols/icons.json')
const exists = (name: string) => {
  const key = name.replace(/_/g, '-')
  return key in set.icons || key in set.aliases
}

const files = (dir: string): string[] =>
  fs
    .readdirSync(dir, { withFileTypes: true })
    .flatMap(e => (e.isDirectory() ? files(path.join(dir, e.name)) : [path.join(dir, e.name)]))
const sources = files('src')
  .filter(f => /\.(vue|ts|css|scss)$/.test(f) && !f.endsWith('.spec.ts'))
  .map(f => [f, fs.readFileSync(f, 'utf8')] as const)

const NAME = `'([a-z0-9]+(?:[_-][a-z0-9]+)*)'`

describe('the icons', () => {
  it('named in the interface are all in the set', () => {
    const missing: string[] = []
    let seen = 0
    for (const [file, text] of sources) {
      const names = [
        // <AppIcon icon="…">, prepend-icon="…"
        ...[...text.matchAll(/(?<=[\s-])icon="([^"$:{}.]+)"/g)].map(m => m[1]),
        // icon: '…'
        ...[...text.matchAll(new RegExp(`\\bicon: ${NAME}`, 'g'))].map(m => m[1]),
        // const TYPE_ICON: Record<string, string> = { …: '…' }
        ...[...text.matchAll(/ICONS?: Record<string, string> = \{([^}]*)\}/g)].flatMap(m =>
          [...m[1].matchAll(new RegExp(`: ${NAME}`, 'g'))].map(n => n[1]),
        ),
        // :icon="open ? '…' : '…'"
        ...[...text.matchAll(/:icon="([^"]*)"/g)].flatMap(m =>
          [...m[1].matchAll(new RegExp(`[?:]\\s*${NAME}`, 'g'))].map(n => n[1]),
        ),
      ]
      seen += names.length
      missing.push(...names.filter(n => !exists(n)).map(n => `${file}: ${n}`))
    }
    expect(seen).toBeGreaterThan(300)
    expect(missing).toEqual([])
  })

  it('come from no icon font', () => {
    const found = sources.filter(([, text]) => /\bmdi-[a-z]|\bpi pi-|@mdi\/|primeicons/.test(text))
    expect(found.map(([file]) => file)).toEqual([])
    const { dependencies } = JSON.parse(fs.readFileSync('package.json', 'utf8'))
    expect(Object.keys(dependencies).filter(d => /primeicons|@mdi/.test(d))).toEqual([])
  })

  it('Vuetify draws itself are all in the set too', () => {
    const own = fs.readFileSync('node_modules/vuetify/lib/iconsets/mdi.js', 'utf8')
    const wanted = [...own.matchAll(/^ {2}(\w+): '/gm)].map(m => m[1])
    expect(wanted.length).toBeGreaterThan(40)
    expect(wanted.filter(name => !exists(String(aliases[name] ?? '?')))).toEqual([])
  })
})

it('no source file names an outside font or icon server', () => {
  const hosts = /fonts\.(googleapis|gstatic)\.com|api\.(iconify\.design|simplesvg\.com|unisvg\.com)/
  const page = [['index.html', fs.readFileSync('index.html', 'utf8')] as const]
  expect([...sources, ...page].filter(([, t]) => hosts.test(t)).map(([f]) => f)).toEqual([])
})
