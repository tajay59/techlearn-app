import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { expect, it } from 'vitest'
import { KINDS, actionText, actorText, detailTexts, targetText, timeText } from './auditLog'

it('every action and kind the API can answer with has its words', () => {
  const spec = readFileSync(resolve('../docs/api/tutorial-svc.openapi.yaml'), 'utf8')
  const actions = new Set(Array.from(spec.matchAll(/^\s*- ([a-z_]+\.[a-z_]+)$/gm), m => m[1]))
  expect(actions.size).toBeGreaterThan(30)
  expect([...actions].filter(action => actionText(action) === action)).toEqual([])
  const kinds = [...actions].map(action => action.split('.')[0])
  expect(kinds.filter(kind => !KINDS[kind] && !['theme', 'banners'].includes(kind))).toEqual([])
})

it('an action of a newer server is shown by its name', () => {
  expect(actionText('badge.award')).toBe('badge.award')
  expect(actionText('tutorial.sing')).toBe('tutorial.sing')
})

it('says who did it, also when the account is gone', () => {
  expect(actorText({ id: '1', name: 'Ann', role: 'admin' })).toBe('Ann')
  expect(actorText({ id: '1', name: null, role: 'admin' })).toBe('Deleted account')
  expect(actorText({ id: null, name: null, role: 'system' })).toBe('System')
})

it('names what it was done to', () => {
  expect(targetText({ type: 'tutorial', id: '1', name: 'Ohm’s law' })).toBe('Ohm’s law')
  expect(targetText({ type: 'user', id: '1', name: null })).toBe('Deleted account')
  expect(targetText({ type: 'settings', id: 'platform', name: null })).toBe('Site settings')
  expect(targetText({ type: 'asset', id: 'ab12', name: null })).toBe('ab12')
})

it('puts what changed in a few words', () => {
  expect(detailTexts({ from_status: 'draft', to_status: 'in_review', version_number: 4 })).toEqual([
    'draft → in review',
    'v4',
  ])
  expect(detailTexts({ from_status: 'published', to_status: 'published' })).toEqual(['published'])
  expect(detailTexts({ from_status: 'archived' })).toEqual(['archived'])
  expect(detailTexts({ role_from: 'author', role_to: 'editor' })).toEqual(['author → editor'])
  expect(detailTexts({ role: 'author' })).toEqual(['author'])
  expect(detailTexts({ changed_fields: ['name', 'image_url'] })).toEqual(['name, image url'])
  expect(detailTexts({})).toEqual([])
})

it('gives the time on the reader’s clock', () => {
  expect(timeText(new Date(2026, 0, 5, 9, 7).toISOString())).toBe('2026-01-05 09:07')
})
