// The interface takes its colours from the tokens (design brief 3), so that an
// admin's brand and the dark mode reach every screen. Tailwind's own colours stay
// out of what has been moved to them; `TO_DO` is the rest, and may only shrink.
// @vitest-environment node
/// <reference types="node" />
import fs from 'node:fs'
import path from 'node:path'
import { describe, expect, it } from 'vitest'

const TO_DO = [
  'src/components/admin/',
  'src/components/builder/',
  'src/components/shared/',
  'src/pages/admin/',
  'src/pages/builder/',
  'src/pages/review/',
]

// Text over a picture or a video is white in both modes, so text-white may stay.
const STOCK = new RegExp(
  '(?<![\\w-])(?:bg-white|(?:bg|text|border(?:-[trblxy])?|ring|divide|from|to|via|placeholder|fill|stroke|outline|decoration|accent|caret|shadow)-' +
    '(?:gray|slate|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\\d+)(?![\\w-])',
  'g',
)

const files = (dir: string): string[] =>
  fs
    .readdirSync(dir, { withFileTypes: true })
    .flatMap(e => (e.isDirectory() ? files(path.join(dir, e.name)) : [path.join(dir, e.name)]))
const used = files('src')
  .filter(f => /\.(vue|ts)$/.test(f) && !f.endsWith('.spec.ts'))
  .map(f => ({
    file: f.replace(/\\/g, '/'),
    colours: [...new Set(fs.readFileSync(f, 'utf8').match(STOCK) ?? [])],
  }))
  .filter(f => f.colours.length)

describe('the colours', () => {
  it('come from the tokens', () => {
    expect(used.filter(f => !TO_DO.some(d => f.file.startsWith(d)))).toEqual([])
  })

  it('that are still to do have work left', () => {
    expect(TO_DO.filter(d => !used.some(f => f.file.startsWith(d)))).toEqual([])
  })
})
