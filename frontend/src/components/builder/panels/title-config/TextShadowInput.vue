<script setup lang="ts">
import { computed, useId } from 'vue'
import type { TextShadow } from '@/types/blocks/textConfig'

const props = defineProps<{
  modelValue: TextShadow | undefined
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: TextShadow | undefined): void
}>()

const id = useId()
const FIELDS = [
  { key: 'x', label: 'X (px)' },
  { key: 'y', label: 'Y (px)' },
  { key: 'blur', label: 'Blur (px)' },
] as const

const shadow = computed<TextShadow>(
  () => props.modelValue ?? { x: 0, y: 2, blur: 4, color: '#00000040' },
)

function patch(field: keyof TextShadow, raw: string) {
  const next: TextShadow = { ...shadow.value }
  if (field === 'color') {
    next.color = raw
  } else {
    next[field] = parseFloat(raw) || 0
  }
  // Emit undefined when everything is at its zero state
  const isEmpty =
    next.x === 0 && next.y === 0 && next.blur === 0 && (!next.color || next.color === 'transparent')
  emit('update:modelValue', isEmpty ? undefined : next)
}

function clear() {
  emit('update:modelValue', undefined)
}
</script>

<template>
  <div>
    <div class="flex items-center justify-between">
      <span class="insp-label">Text shadow</span>
      <button v-if="modelValue" type="button" class="insp-action" @click="clear">Remove</button>
      <button
        v-else
        type="button"
        class="insp-action"
        @click="emit('update:modelValue', { x: 1, y: 2, blur: 4, color: '#00000066' })"
      >
        Add shadow
      </button>
    </div>
    <div v-if="modelValue" class="mt-1 space-y-3">
      <div class="grid grid-cols-3 gap-2">
        <div v-for="f in FIELDS" :key="f.key">
          <label class="insp-label" :for="`${id}-${f.key}`">{{ f.label }}</label>
          <input
            :id="`${id}-${f.key}`"
            :value="shadow[f.key]"
            type="number"
            step="1"
            :min="f.key === 'blur' ? 0 : undefined"
            class="field field-sm"
            @input="patch(f.key, ($event.target as HTMLInputElement).value)"
          />
        </div>
      </div>
      <div>
        <label class="insp-label" :for="`${id}-color`">Color</label>
        <div class="flex items-center gap-2">
          <input
            :id="`${id}-color`"
            :value="shadow.color"
            type="text"
            placeholder="#00000040"
            class="field field-sm font-mono"
            @input="patch('color', ($event.target as HTMLInputElement).value)"
          />
          <input
            :value="(shadow.color || '#000000').slice(0, 7)"
            type="color"
            class="insp-swatch"
            aria-label="Shadow color"
            @input="patch('color', ($event.target as HTMLInputElement).value)"
          />
        </div>
      </div>
    </div>
  </div>
</template>
