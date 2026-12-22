import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '@/composables/useApi'
import type { Tutorial, TutorialDifficulty, TutorialStatus, TutorialTheme } from '@/types/tutorial'

export interface TutorialCreate {
  title: string
  subtitle?: string
  description?: string
  category?: string
  tags?: string[]
}

/** A tutorial's details (PUT /tutorials/{id}): only the fields sent change. */
export interface TutorialUpdate extends Partial<TutorialCreate> {
  slug?: string
  metadata?: { difficulty?: TutorialDifficulty | null }
}

export const useTutorialStore = defineStore('tutorial', () => {
  const tutorials = ref<Tutorial[]>([])
  const current = ref<Tutorial | null>(null)
  const loading = ref(false)

  async function fetchMine() {
    loading.value = true
    try {
      const res = await api.get<{ data?: Tutorial[] } | Tutorial[]>('/tutorials')
      const raw = res.data
      tutorials.value = Array.isArray(raw) ? raw : (raw.data ?? [])
    } finally {
      loading.value = false
    }
  }

  async function fetchOne(id: string) {
    const res = await api.get<Tutorial>(`/tutorials/${id}`)
    current.value = res.data
    return res.data
  }

  async function create(body: TutorialCreate): Promise<Tutorial> {
    const res = await api.post<Tutorial>('/tutorials', body)
    tutorials.value.unshift(res.data)
    return res.data
  }

  async function update(id: string, body: TutorialUpdate): Promise<Tutorial> {
    const res = await api.put<Tutorial>(`/tutorials/${id}`, body)
    const idx = tutorials.value.findIndex(t => t.id === id)
    if (idx !== -1) tutorials.value[idx] = res.data
    if (current.value?.id === id) current.value = res.data
    return res.data
  }

  async function remove(id: string) {
    await api.delete(`/tutorials/${id}`)
    tutorials.value = tutorials.value.filter(t => t.id !== id)
    if (current.value?.id === id) current.value = null
  }

  async function transition(id: string, action: string): Promise<TutorialStatus> {
    const res = await api.post<{ status: TutorialStatus }>(`/tutorials/${id}/${action}`)
    const idx = tutorials.value.findIndex(t => t.id === id)
    if (idx !== -1) tutorials.value[idx].status = res.data.status
    if (current.value?.id === id) current.value.status = res.data.status
    return res.data.status
  }

  async function updateTheme(id: string, theme: TutorialTheme): Promise<Tutorial> {
    const res = await api.patch<Tutorial>(`/tutorials/${id}/theme`, theme)
    if (current.value?.id === id) current.value = { ...current.value, theme: res.data.theme }
    const idx = tutorials.value.findIndex(t => t.id === id)
    if (idx !== -1) tutorials.value[idx] = { ...tutorials.value[idx], theme: res.data.theme }
    return res.data
  }

  /** Publishes the named version of a published tutorial (editors and admins). */
  async function pushLive(id: string, versionId: string): Promise<void> {
    await api.post(`/tutorials/${id}/push-live`, { version_id: versionId })
  }

  return {
    tutorials,
    current,
    loading,
    fetchMine,
    fetchOne,
    create,
    update,
    remove,
    transition,
    updateTheme,
    pushLive,
  }
})
