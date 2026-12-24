/// <reference types="node" />
import fs from 'node:fs'
import { describe, expect, it } from 'vitest'
import rules from '../../../tests/contracts/theme.json'
import { FONT_OPTIONS, droppedFont, droppedFontsIn, fontName } from './tutorialFonts'

const offered = FONT_OPTIONS.filter(f => f.value)

describe('the fonts offered for tutorials', () => {
  it('are those of the contract with settings-svc', () => {
    expect(offered.map(f => f.label).sort()).toEqual([...rules.tutorial_fonts].sort())
  })

  it('each have a stylesheet, unless the interface or the computer has the font', () => {
    const sheets = fs.readdirSync('src/assets/tutorial-fonts').map(f => f.replace('.css', ''))
    const elsewhere = ['Geist', 'JetBrains Mono', 'Fira Code', 'Georgia', 'Courier New']
    const wanted = offered.map(f => f.label).filter(name => !elsewhere.includes(name))
    expect(sheets.sort()).toEqual(wanted.map(n => n.toLowerCase().replace(/ /g, '-')).sort())
  })

  it('name themselves first in their stack and end in a generic family', () => {
    for (const { label, value } of offered) {
      expect(fontName(value)).toBe(label)
      expect(value).toMatch(/, (sans-serif|serif|monospace)$/)
    }
  })
})

describe('a font no longer offered', () => {
  it.each([
    ["'Alex Brush', cursive", 'Alex Brush'],
    ['Pacifico, cursive', 'Pacifico'],
    ['&quot;Playfair Display&quot;, serif', 'Playfair Display'],
    ["'DM Sans', sans-serif", null],
    ['Geist', null],
    ['var(--font-sans)', null],
    ['ui-monospace, monospace', null],
    ['inherit', null],
    ['', null],
    [undefined, null],
  ])('%s -> %s', (stack, name) => expect(droppedFont(stack)).toBe(name))

  it('is found wherever a block names it, once', () => {
    const block = {
      style: { fontFamily: 'Pacifico, cursive', color: 'Pacifico' },
      props: {
        title: 'Rokkitt, serif',
        ctaStyle: { fontFamily: 'Rubik, sans-serif' },
        items: [{ typography: { fontFamily: 'Pacifico, cursive' } }, null],
      },
    }
    expect(droppedFontsIn(block)).toEqual(['Pacifico', 'Rubik'])
    expect(droppedFontsIn({ style: { fontFamily: 'Lato, sans-serif' } })).toEqual([])
    expect(droppedFontsIn(undefined)).toEqual([])
  })
})
