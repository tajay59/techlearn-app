import { defineStore } from 'pinia'
import { ref, nextTick } from 'vue'
import type { AnyBlock } from '@/types/tutorial'

export const useBuilderUIStore = defineStore('builderUI', () => {
  const selectedId = ref<string | null>(null)
  const previewMode = ref<'edit' | 'preview' | 'mobile'>('edit')
  const drawerBlock = ref<AnyBlock | null>(null)
  const openDrawer = ref(false)
  // Counts the times the drawer's block was replaced by another copy of it. The
  // panels keep lists of their own while open, so each time they start afresh.
  const drawerRefreshes = ref(0)
  const componentDrawer = ref(true)
  // Set by BuilderImageHotspot when user clicks an existing pin; cleared by the drawer panel after handling
  const focusedPinId = ref<string | null>(null)

  function selectBlock(id: string | null) {
    selectedId.value = id
  }

  function showDrawer(block: AnyBlock) {
    drawerBlock.value = block
    openDrawer.value = false
    nextTick(() => {
      openDrawer.value = true
    })
  }

  function closeDrawer() {
    openDrawer.value = false
  }

  function notifyBlockRemoved(id: string) {
    if (drawerBlock.value?.id === id) {
      openDrawer.value = false
      drawerBlock.value = null
    }
    if (selectedId.value === id) {
      selectedId.value = null
    }
  }

  /** After undo, redo or a reload: every block on the page is a new object. */
  function refreshDrawer(find: (id: string) => AnyBlock | null) {
    const id = drawerBlock.value?.id
    const block = id ? find(id) : null
    if (block) {
      drawerBlock.value = block
      drawerRefreshes.value++
    } else if (id) notifyBlockRemoved(id)
    if (selectedId.value && !find(selectedId.value)) selectedId.value = null
  }

  function reset() {
    selectedId.value = null
    previewMode.value = 'edit'
    drawerBlock.value = null
    openDrawer.value = false
    componentDrawer.value = true // the palette, as edit mode shows it
  }

  return {
    selectedId,
    previewMode,
    drawerBlock,
    openDrawer,
    drawerRefreshes,
    refreshDrawer,
    selectBlock,
    showDrawer,
    closeDrawer,
    notifyBlockRemoved,
    reset,
    componentDrawer,
    focusedPinId,
  }
})
