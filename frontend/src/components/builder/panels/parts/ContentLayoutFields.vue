<script setup lang="ts">
// How the parts inside a block are lined up (CSS flexbox).
type Part = 'justify' | 'align' | 'wrap' | 'gap'
defineProps<{ value: (part: Part) => string; set: (part: Part, value: string) => void }>()

const JUSTIFY = {
  'flex-start': 'start',
  center: 'center',
  'flex-end': 'end',
  'space-between': 'between',
  'space-around': 'around',
  'space-evenly': 'evenly',
}
const ALIGN = {
  'flex-start': 'start',
  center: 'center',
  'flex-end': 'end',
  stretch: 'stretch',
  baseline: 'baseline',
}
const WRAP = { nowrap: 'nowrap', wrap: 'wrap', 'wrap-reverse': 'wrap-reverse' }
const GROUPS = [
  { part: 'justify', label: 'Justify content', options: JUSTIFY, none: 'flex-start' },
  { part: 'align', label: 'Align items', options: ALIGN, none: 'flex-start' },
  { part: 'wrap', label: 'Wrap', options: WRAP, none: 'nowrap' },
] as const
</script>

<template>
  <div class="space-y-3">
    <div v-for="group in GROUPS" :key="group.part" role="group" :aria-label="group.label">
      <div class="insp-label">{{ group.label }}</div>
      <div class="grid grid-cols-3 gap-1">
        <button
          v-for="(text, option) in group.options"
          :key="option"
          type="button"
          class="insp-cell h-8 text-[12.5px]"
          :aria-pressed="(value(group.part) || group.none) === option"
          @click="set(group.part, option)"
        >
          {{ text }}
        </button>
      </div>
    </div>
    <div>
      <div class="insp-label">Gap</div>
      <VTextField
        :model-value="value('gap')"
        placeholder="0.75rem"
        aria-label="Gap"
        @update:model-value="v => set('gap', v ?? '')"
      />
    </div>
  </div>
</template>
