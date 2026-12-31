<script setup lang="ts">
// Moves an item of a list up or down, without dragging. The list needs a key
// for each item, so that these buttons go along with the item they move.
import { nextTick, ref } from 'vue'

const props = defineProps<{ index: number; count: number }>()
const emit = defineEmits<{ move: [by: -1 | 1] }>()

const buttons = ref<HTMLButtonElement[]>([])
const place = ref('')
const MOVES = [
  { by: -1, title: 'Move up', icon: 'arrow_upward' },
  { by: 1, title: 'Move down', icon: 'arrow_downward' },
] as const

const atEnd = (by: -1 | 1) => (by < 0 ? props.index === 0 : props.index === props.count - 1)

async function move(by: -1 | 1) {
  emit('move', by)
  await nextTick()
  place.value = `Now ${props.index + 1} of ${props.count}`
  // Moving takes the focus away, and at an end the pressed button is off
  const pressed = by < 0 ? 0 : 1
  buttons.value[atEnd(by) ? 1 - pressed : pressed]?.focus()
}
</script>

<template>
  <span class="inline-flex shrink-0">
    <button
      v-for="m in MOVES"
      :key="m.title"
      ref="buttons"
      type="button"
      class="insp-icon"
      :title="m.title"
      :aria-label="m.title"
      :disabled="atEnd(m.by)"
      @click="move(m.by)"
    >
      <AppIcon :icon="m.icon" size="16" />
    </button>
    <span class="sr-only" role="status">{{ place }}</span>
  </span>
</template>
