<script setup lang="ts">
// An image's description, changed where it is shown.
import { nextTick, onBeforeUnmount, ref } from 'vue'
import type { Asset } from '@/composables/useAssets'

const props = defineProps<{
  asset: Asset
  save: (asset: Asset, altText: string) => Promise<unknown>
}>()

const editing = ref(false)
const draft = ref('')
const saved = ref(false)
const box = ref<HTMLInputElement | null>(null)
let timer: ReturnType<typeof setTimeout> | undefined
onBeforeUnmount(() => clearTimeout(timer))

async function start() {
  draft.value = props.asset.alt_text ?? ''
  editing.value = true
  await nextTick()
  box.value?.focus()
}

async function commit() {
  if (!editing.value) return
  editing.value = false
  if (draft.value === (props.asset.alt_text ?? '')) return
  await props.save(props.asset, draft.value)
  saved.value = true
  clearTimeout(timer)
  timer = setTimeout(() => (saved.value = false), 2000)
}
</script>

<template>
  <input
    v-if="editing"
    ref="box"
    v-model="draft"
    class="field field-sm"
    aria-label="Alt text"
    placeholder="Alt text…"
    maxlength="500"
    @blur="commit"
    @keydown.enter.prevent="commit"
    @keydown.escape.prevent="editing = false"
  />
  <button
    v-else
    type="button"
    class="flex min-h-7 max-w-full items-center gap-1.5 text-left text-[13px] text-b-muted hover:text-b-ink"
    title="Edit alt text"
    @click="start"
  >
    <AppIcon icon="edit-outline" size="14" class="shrink-0" />
    <span class="truncate">{{ asset.alt_text || 'Add alt text' }}</span>
    <template v-if="saved">
      <AppIcon icon="check" size="16" class="shrink-0 text-st-success" />
      <span class="sr-only" role="status">Saved</span>
    </template>
  </button>
</template>
