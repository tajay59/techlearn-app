import { describe, expect, it } from 'vitest'
import { objectId, seriesSlug, seriesUrl } from './seriesUrl'

const ID = '6b292a5d8257d999e1439d43'

describe('seriesUrl', () => {
  it('builds the address for a plain ObjectId', () => {
    expect(seriesUrl(ID)).toBe(`/series/${ID}`)
    expect(seriesUrl(ID, 'push-live')).toBe(`/series/${ID}/push-live`)
    expect(seriesUrl(ID.toUpperCase(), 'content')).toBe(`/series/${ID.toUpperCase()}/content`)
  })

  it.each([
    ['../tutorials/6b292a5d8257d999e1439d43'],
    ['..%2Ftutorials%2F6b292a5d8257d999e1439d43'],
    [`${ID}/../../tutorials/${ID}`],
    [`${ID}?x=1`],
    [`${ID}#x`],
    ['new'],
    [''],
    [' ' + ID],
    [ID + 'a'],
    [ID.slice(1)],
    [undefined],
    [null],
    [42],
    [['../tutorials', ID]],
  ])('sends nothing for %j', value => {
    expect(seriesUrl(value)).toBeUndefined()
    expect(seriesUrl(value, 'approve')).toBeUndefined()
    expect(objectId(value)).toBeUndefined()
  })
})

describe('seriesSlug', () => {
  it('accepts an address slugify makes', () => {
    expect(seriesSlug('avr-basics')).toBe('avr-basics')
    expect(seriesSlug('a'.repeat(100))).toBe('a'.repeat(100))
  })

  it.each([
    ['../tutorials/x'],
    ['a/b'],
    ['a%2Fb'],
    ['a.b'],
    [''],
    ['a'.repeat(101)],
    [undefined],
    [7],
  ])('refuses %j', value => {
    expect(seriesSlug(value)).toBeUndefined()
  })
})
