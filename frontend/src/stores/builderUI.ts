import { defineStore } from 'pinia'
import { ref, nextTick, shallowRef } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { BlockLook } from '@/utils/blockLook'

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

  // The last block taken off the page, for the page to say so and move the focus
  const removed = shallowRef<{ next: string | null } | null>(null)

  // The last copy made of a block, for the same reason
  const copied = shallowRef<AnyBlock | null>(null)

  // The look taken with Copy, for other blocks and other tutorials too
  const copiedLook = shallowRef<BlockLook | null>(null)

  function notifyBlockCopied(copy: AnyBlock) {
    copied.value = copy
  }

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

  /** `next` is the block that the keyboard goes on from. */
  function notifyBlockRemoved(id: string, next: string | null = null) {
    removed.value = { next }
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
    notifyBlockCopied,
    notifyBlockRemoved,
    copied,
    copiedLook,
    removed,
    reset,
    componentDrawer,
    focusedPinId,
  }
})
