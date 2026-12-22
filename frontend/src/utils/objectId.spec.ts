import { describe, expect, it } from 'vitest'
import { objectId } from './objectId'

describe('objectId', () => {
  it('lets an ObjectId through', () => {
    expect(objectId('6b286584829f5dcccca615fe')).toBe('6b286584829f5dcccca615fe')
    expect(objectId('6B286584829F5DCCCCA615FE')).toBe('6B286584829F5DCCCCA615FE')
  })

  it.each([
    '../6b286584829f5dcccca615fe/approve',
    '6b286584829f5dcccca615fe/../x',
    '6b286584829f5dcccca615fe%2F..',
    '6b286584829f5dcccca615fe?x=1',
    '6b286584829f5dcccca615fe#x',
    '6b286584829f5dcccca615f',
    '6b286584829f5dcccca615fe0',
    '6b286584829f5dcccca615fg',
    ' 6b286584829f5dcccca615fe',
    '6b286584829f5dcccca615fe\n',
    'new',
    '',
  ])('refuses %j', value => {
    expect(objectId(value)).toBeUndefined()
  })

  it.each([undefined, null, 1, ['6b286584829f5dcccca615fe'], {}])(
    'refuses a non-string %j',
    value => {
      expect(objectId(value)).toBeUndefined()
    },
  )
})
