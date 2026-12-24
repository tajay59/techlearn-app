import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '@/composables/useApi'
import { droppedFont, fontName } from '@/utils/tutorialFonts'
import type { FontPair, PairResult } from '@/types/fontPairing'

type PairingMap = Map<string, PairResult[]>

export const useFontPairingStore = defineStore('fontPairing', () => {
  const pairs = ref<FontPair[]>([])
  const pairingMap = ref<PairingMap>(new Map())
  const loaded = ref(false)

  function _buildGraph(data: FontPair[]): PairingMap {
    const map = new Map<string, PairResult[]>()
    for (const pair of data) {
      // Pairs an admin added earlier hold a CSS stack ("Inter, sans-serif")
      const font_a = fontName(pair.font_a)
      const font_b = fontName(pair.font_b)
      const { score } = pair
      // A pair with a font no longer offered stays stored, but isn't suggested
      if (droppedFont(font_a) || droppedFont(font_b)) continue
      if (!map.has(font_a)) map.set(font_a, [])
      if (!map.has(font_b)) map.set(font_b, [])
      map.get(font_a)!.push({ font: font_b, score })
      map.get(font_b)!.push({ font: font_a, score })
    }
    for (const list of map.values()) {
      list.sort((a, b) => b.score - a.score)
    }
    return map
  }

  async function fetchPairs() {
    if (loaded.value) return
    const { data } = await api.get<FontPair[]>('/font-pairings')
    pairs.value = data
    pairingMap.value = _buildGraph(data)
    loaded.value = true
  }

  function lookup(fontName: string, minScore = 0): PairResult[] {
    return (pairingMap.value.get(fontName) ?? []).filter(r => r.score >= minScore)
  }

  // Admin: create / update / delete — mutate pairs + rebuild graph
  async function createPair(font_a: string, font_b: string, score: number): Promise<FontPair> {
    const { data } = await api.post<FontPair>('/font-pairings', { font_a, font_b, score })
    pairs.value.push(data)
    pairingMap.value = _buildGraph(pairs.value)
    return data
  }

  async function updatePairScore(id: string, score: number): Promise<void> {
    const { data } = await api.patch<FontPair>(`/font-pairings/${id}`, { score })
    const idx = pairs.value.findIndex(p => p.id === id)
    if (idx !== -1) pairs.value[idx] = data
    pairingMap.value = _buildGraph(pairs.value)
  }

  async function deletePair(id: string): Promise<void> {
    await api.delete(`/font-pairings/${id}`)
    pairs.value = pairs.value.filter(p => p.id !== id)
    pairingMap.value = _buildGraph(pairs.value)
  }

  return { pairs, loaded, fetchPairs, lookup, createPair, updatePairScore, deletePair }
})
