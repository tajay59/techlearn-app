import { defineStore } from 'pinia'
import { ref, nextTick } from 'vue'
import type { AnyBlock } from '@/types/tutorial'

export const useBuilderUIStore = defineStore('builderUI', () => {
  const selectedId = ref<string | null>(null)
  const previewMode = ref<'edit' | 'preview' | 'mobile'>('edit')
  const drawerBlock = ref<AnyBlock | null>(null)
  const openDrawer = ref(false)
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
    selectBlock,
    showDrawer,
    closeDrawer,
    notifyBlockRemoved,
    reset,
    componentDrawer,
    focusedPinId,
  }
})
