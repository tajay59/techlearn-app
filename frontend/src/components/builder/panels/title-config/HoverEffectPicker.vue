<script setup lang="ts">
import { computed } from 'vue'
import type { HoverAnimation, HoverAnimationType } from '@/types/blocks/textConfig'

const props = defineProps<{
  modelValue: HoverAnimation | undefined
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: HoverAnimation | undefined): void
}>()

const anim = computed<HoverAnimation>(() => props.modelValue ?? {})

function patch(update: Partial<HoverAnimation>) {
  emit('update:modelValue', { ...anim.value, ...update })
}

const TYPE_OPTIONS: { value: HoverAnimationType; label: string }[] = [
  { value: 'none', label: 'None' },
  { value: 'lift', label: 'Lift' },
  { value: 'glow', label: 'Glow' },
  { value: 'scale', label: 'Scale' },
  { value: 'underline', label: 'Underline' },
]

const activeType = computed(() => anim.value.type ?? 'none')
const isNone = computed(() => activeType.value === 'none')
</script>

<template>
  <div class="space-y-3">
    <!-- Pill strip -->
    <div class="flex gap-1 overflow-x-auto pb-1 hide-scrollbar">
      <button
        v-for="t in TYPE_OPTIONS"
        :key="t.value"
        class="flex-none px-3 h-8 rounded-full text-[11px] border transition-all whitespace-nowrap"
        :class="
          activeType === t.value
            ? 'bg-blue-50 border-blue-300 text-blue-600 font-medium'
            : 'bg-white border-gray-200 text-gray-500 hover:border-gray-300'
        "
        @click="patch({ type: t.value })"
      >
        {{ t.label }}
      </button>
    </div>

    <!-- Duration -->
    <div v-if="!isNone" class="space-y-1">
      <label class="corner-label">Duration</label>
      <div class="relative w-32">
        <input
          :value="Math.round((anim.duration ?? 0.2) * 1000)"
          type="number"
          step="50"
          min="50"
          max="1000"
          class="sid-input pr-7"
          @input="patch({ duration: parseInt(($event.target as HTMLInputElement).value) / 1000 })"
        />
        <span class="unit-label">ms</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.sid-input {
  width: 100%;
  padding: 0.3rem 0.5rem;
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
.corner-label {
  display: block;
  font-size: 0.625rem;
  color: #6b7280;
  margin-bottom: 0.125rem;
}
.unit-label {
  position: absolute;
  right: 0.375rem;
  top: 50%;
  transform: translateY(-50%);
  font-size: 0.625rem;
  color: #9ca3af;
  pointer-events: none;
}
.hide-scrollbar::-webkit-scrollbar {
  display: none;
}
.hide-scrollbar {
  -ms-overflow-style: none;
  scrollbar-width: none;
}
</style>
