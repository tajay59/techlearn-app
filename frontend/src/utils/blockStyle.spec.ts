import { expect, it } from 'vitest'
import contract from '../../../tests/contracts/block-style.json'
import { BLOCK_STYLE_NAMES, blockStyle } from './blockStyle'

it("keeps the builder's settings and nothing else", () => {
  const own = { padding: '1rem', backgroundColor: '#eef', order: 2 }
  const more = {
    position: 'sticky',
    zIndex: 5,
    '--b-card': 'red',
    constructor: 'x',
    color: ['red'],
  }
  expect(blockStyle({ ...own, ...more, width: '', height: null })).toEqual(own)
  expect(blockStyle(undefined)).toEqual({})
  expect(blockStyle('padding: 1rem')).toEqual({})
})

it('has the names that tutorial-svc keeps', () => {
  expect(BLOCK_STYLE_NAMES).toEqual(contract)
})
