<script setup lang="ts">
// Takes a block's look to other blocks, so that ten callouts can match without
// styling each of them, and gives a block the look of a new one.
import { computed, ref, watch } from 'vue'
import { useBuilderStore } from '@/stores/builder'
import { useBuilderUIStore } from '@/stores/builderUI'
import type { AnyBlock } from '@/types/tutorial'
import { freshLook, lookOf, sameLook } from '@/utils/blockLook'

const props = defineProps<{ block: AnyBlock }>()

const builder = useBuilderStore()
const ui = useBuilderUIStore()

const said = ref('')
watch(
  () => props.block.id,
  () => (said.value = ''),
)

// The buttons are aria-disabled, not disabled: one that has just been pressed
// keeps the keyboard's place.
const look = computed(() => lookOf(props.block))
const isFresh = computed(() => sameLook(look.value, freshLook(props.block.type)))
const canPaste = computed(() => !!ui.copiedLook && !sameLook(look.value, ui.copiedLook))

function copy() {
  ui.copiedLook = look.value
  said.value = 'Look copied. Open another block’s settings and choose Paste.'
}
function paste() {
  if (!ui.copiedLook || !canPaste.value) return
  builder.setLook(props.block.id, ui.copiedLook)
  said.value =
    ui.copiedLook.type === props.block.type
      ? 'Look pasted.'
      : 'Background, border and space pasted. The rest belongs to another kind of block.'
}
function reset() {
  if (isFresh.value) return
  builder.setLook(props.block.id, freshLook(props.block.type))
  said.value = 'Look reset. Ctrl+Z brings it back.'
}
</script>

<template>
  <div class="border-b border-b-border px-4 py-1.5">
    <div role="group" aria-label="Look" class="flex items-center gap-4">
      <span class="insp-name mr-auto" aria-hidden="true">Look</span>
      <button type="button" class="insp-action" @click="copy">Copy</button>
      <button type="button" class="insp-action" :aria-disabled="!canPaste" @click="paste">
        Paste
      </button>
      <button type="button" class="insp-action" :aria-disabled="isFresh" @click="reset">
        Reset
      </button>
    </div>
    <p role="status" class="insp-hint !mt-0">{{ said }}</p>
  </div>
</template>
