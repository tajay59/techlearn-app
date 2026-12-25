<script setup lang="ts">
// Padding or margin: one value for all four sides, or one for each. Which of
// the two it is follows from the values, so it is the same when the settings
// are opened again.
import { computed } from 'vue'

export type Side = 'all' | 'top' | 'right' | 'bottom' | 'left'

const props = defineProps<{
  label: 'Padding' | 'Margin'
  /** Reads and writes one of the values. */
  value: (side: Side) => string
  set: (side: Side, value: string) => void
  placeholder?: string
}>()

const SIDES = ['top', 'right', 'bottom', 'left'] as const
const NAMES = { top: 'Top', right: 'Right', bottom: 'Bottom', left: 'Left' }
const linked = computed(() => !SIDES.some(side => props.value(side)))

function toggle() {
  if (linked.value) {
    const all = props.value('all')
    if (all) for (const side of SIDES) props.set(side, all)
    props.set('all', '')
  } else {
    const all = props.value('top') || props.value('all')
    for (const side of SIDES) props.set(side, '')
    props.set('all', all)
  }
}
</script>

<template>
  <div class="space-y-2">
    <div class="flex items-center justify-between">
      <div class="insp-group">{{ label }}</div>
      <button
        type="button"
        class="insp-action"
        :title="linked ? 'One value for all sides' : 'A value for each side'"
        @click="toggle"
      >
        {{ linked ? 'All' : 'Individual' }}
      </button>
    </div>
    <VTextField
      v-if="linked"
      :model-value="value('all')"
      :placeholder="placeholder ?? '0px'"
      :aria-label="label"
      @update:model-value="v => set('all', v ?? '')"
    />
    <div v-else class="grid grid-cols-2 gap-x-3 gap-y-2">
      <div v-for="side in SIDES" :key="side">
        <div class="insp-label">{{ NAMES[side] }}</div>
        <VTextField
          :model-value="value(side)"
          placeholder="0px"
          :aria-label="`${label} ${side}`"
          @update:model-value="v => set(side, v ?? '')"
        />
      </div>
    </div>
  </div>
</template>
