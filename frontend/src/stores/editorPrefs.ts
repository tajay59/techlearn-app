import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '@/composables/useApi'

interface EditorPrefs {
  collapsed_sections: Record<string, boolean>
  pinned_fields: Record<string, string[]>
  extra: Record<string, unknown>
}

const DEFAULTS: EditorPrefs = {
  collapsed_sections: {},
  pinned_fields: {},
  extra: {},
}

const SYNC_DEBOUNCE_MS = 1500

export const useEditorPrefsStore = defineStore('editorPrefs', () => {
  const prefs = ref<EditorPrefs>({
    ...DEFAULTS,
    collapsed_sections: {},
    pinned_fields: {},
    extra: {},
  })
  const loaded = ref(false)

  let syncTimer: ReturnType<typeof setTimeout> | null = null

  function _scheduleSync() {
    if (syncTimer) clearTimeout(syncTimer)
    syncTimer = setTimeout(() => {
      syncTimer = null
      api.put('/users/me/editor-prefs', prefs.value).catch(() => {
        /* non-fatal */
      })
    }, SYNC_DEBOUNCE_MS)
  }

  async function load() {
    if (loaded.value) return
    try {
      const res = await api.get<EditorPrefs>('/users/me/editor-prefs')
      prefs.value = res.data
    } catch {
      // Unauthenticated or server unavailable — use in-memory defaults, don't block the editor
    } finally {
      loaded.value = true
    }
  }

  // ── Section collapse ────────────────────────────────────────────────────────

  function _sectionKey(blockType: string, section: string) {
    return `${blockType}.${section}`
  }

  function isCollapsed(blockType: string, section: string, defaultValue = false): boolean {
    const key = _sectionKey(blockType, section)
    return key in prefs.value.collapsed_sections
      ? prefs.value.collapsed_sections[key]
      : defaultValue
  }

  function setCollapsed(blockType: string, section: string, value: boolean) {
    prefs.value.collapsed_sections[_sectionKey(blockType, section)] = value
    _scheduleSync()
  }

  function toggleSection(blockType: string, section: string) {
    setCollapsed(blockType, section, !isCollapsed(blockType, section))
  }

  // ── Pinned fields ───────────────────────────────────────────────────────────

  function getPinnedFields(blockType: string): string[] {
    return prefs.value.pinned_fields[blockType] ?? []
  }

  function isPinned(blockType: string, fieldPath: string): boolean {
    return getPinnedFields(blockType).includes(fieldPath)
  }

  function togglePin(blockType: string, fieldPath: string) {
    const current = getPinnedFields(blockType)
    const idx = current.indexOf(fieldPath)
    prefs.value.pinned_fields[blockType] =
      idx === -1 ? [...current, fieldPath] : current.filter(f => f !== fieldPath)
    _scheduleSync()
  }

  function reset() {
    if (syncTimer) {
      clearTimeout(syncTimer)
      syncTimer = null
    }
    prefs.value = { collapsed_sections: {}, pinned_fields: {}, extra: {} }
    loaded.value = false
  }

  return {
    prefs,
    loaded,
    load,
    reset,
    isCollapsed,
    setCollapsed,
    toggleSection,
    getPinnedFields,
    isPinned,
    togglePin,
  }
})
