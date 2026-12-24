<script setup lang="ts">
import { computed } from 'vue'
import type { TextShadow } from '@/types/blocks/textConfig'

const props = defineProps<{
  modelValue: TextShadow | undefined
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: TextShadow | undefined): void
}>()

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
  <div class="space-y-2">
    <div class="flex items-center justify-between">
      <span class="field-label">Text shadow</span>
      <button
        v-if="modelValue"
        class="text-[10px] text-gray-400 hover:text-red-500 transition-colors"
        @click="clear"
      >
        Remove
      </button>
      <button
        v-else
        class="text-[10px] text-blue-500 hover:text-blue-700 transition-colors"
        @click="emit('update:modelValue', { x: 1, y: 2, blur: 4, color: '#00000066' })"
      >
        Add shadow
      </button>
    </div>

    <template v-if="modelValue">
      <div class="grid grid-cols-3 gap-2">
        <div>
          <label class="corner-label">X (px)</label>
          <input
            :value="shadow.x"
            type="number"
            step="1"
            class="sid-input"
            @input="patch('x', ($event.target as HTMLInputElement).value)"
          />
        </div>
        <div>
          <label class="corner-label">Y (px)</label>
          <input
            :value="shadow.y"
            type="number"
            step="1"
            class="sid-input"
            @input="patch('y', ($event.target as HTMLInputElement).value)"
          />
        </div>
        <div>
          <label class="corner-label">Blur (px)</label>
          <input
            :value="shadow.blur"
            type="number"
            step="1"
            min="0"
            class="sid-input"
            @input="patch('blur', ($event.target as HTMLInputElement).value)"
          />
        </div>
      </div>
      <div>
        <label class="corner-label">Color</label>
        <div class="flex items-center gap-2">
          <input
            :value="shadow.color || '#000000'"
            type="color"
            class="w-8 h-8 rounded cursor-pointer border border-gray-200 shrink-0"
            @input="patch('color', ($event.target as HTMLInputElement).value)"
          />
          <input
            :value="shadow.color"
            type="text"
            placeholder="#00000040"
            class="sid-input flex-1"
            @input="patch('color', ($event.target as HTMLInputElement).value)"
          />
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.sid-input {
  width: 100%;
  padding: 0.375rem 0.625rem;
  border-radius: var(--brand-radius);
  border: 1px solid #e5e7eb;
  font-size: 0.75rem;
  outline: none;
  transition: border-color 0.15s;
}
.sid-input:focus {
  border-color: #60a5fa;
  box-shadow: 0 0 0 2px #dbeafe;
}
.field-label {
  display: block;
  font-size: 0.75rem;
  color: #4b5563;
}
.corner-label {
  display: block;
  font-size: 0.625rem;
  color: #6b7280;
  margin-bottom: 0.125rem;
}
</style>
