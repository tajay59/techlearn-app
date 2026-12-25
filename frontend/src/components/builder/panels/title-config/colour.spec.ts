import { expect, it } from 'vitest'
import { INHERITED_TEXT, applyColorOpacity, colorToBaseHex, opacityOf } from './colour'

it('reads a colour and its opacity from what a title stores', () => {
  expect([colorToBaseHex('rgba(18, 52, 86, 0.40)'), opacityOf('rgba(18, 52, 86, 0.40)')]).toEqual([
    '#123456',
    40,
  ])
  expect([colorToBaseHex('#12345680'), opacityOf('#12345680')]).toEqual(['#123456', 50])
  expect([colorToBaseHex(undefined), opacityOf(undefined)]).toEqual([INHERITED_TEXT, 100])
})

it('stores a plain colour at full opacity, and rgba below it', () => {
  expect(applyColorOpacity('#123456', 100)).toBe('#123456')
  expect(applyColorOpacity('#123456', 40)).toBe('rgba(18, 52, 86, 0.40)')
})
