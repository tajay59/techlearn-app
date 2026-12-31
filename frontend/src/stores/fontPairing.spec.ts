import { createPinia, setActivePinia } from 'pinia'
import { expect, it, vi } from 'vitest'
import api from '@/composables/useApi'
import { useFontPairingStore } from './fontPairing'

vi.mock('@/composables/useApi', () => ({ default: { get: vi.fn() } }))

const pair = (font_a: string, font_b: string, score: number) => ({
  id: font_a + font_b,
  font_a,
  font_b,
  score,
})

it('suggests only fonts still offered, and keeps every pair for the admin', async () => {
  setActivePinia(createPinia())
  const stored = [
    pair('Merriweather', 'Open Sans', 82),
    pair('Merriweather', 'Rubik', 90),
    pair('Orbitron', 'Saira', 79),
    // As the admin's form stored them before
    pair("'DM Sans', sans-serif", 'Merriweather, serif', 95),
  ]
  vi.mocked(api.get).mockResolvedValue({ data: stored })
  const store = useFontPairingStore()
  await store.fetchPairs()

  expect(store.lookup('Merriweather')).toEqual([
    { font: 'DM Sans', score: 95 },
    { font: 'Open Sans', score: 82 },
  ])
  expect(store.lookup('DM Sans')).toEqual([{ font: 'Merriweather', score: 95 }])
  expect(store.lookup('Orbitron')).toEqual([])
  expect(store.pairs).toEqual(stored)
})
