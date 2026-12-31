<script setup lang="ts">
import { computed, useId } from 'vue'
import type { HoverAnimation, HoverAnimationType } from '@/types/blocks/textConfig'
import ChoiceBar from '../parts/ChoiceBar.vue'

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
const id = useId()
</script>

<template>
  <div class="space-y-4">
    <ChoiceBar
      :model-value="activeType"
      label="Hover animation"
      :options="TYPE_OPTIONS"
      :columns="3"
      @update:model-value="patch({ type: $event })"
    />
    <div v-if="!isNone">
      <label class="insp-label" :for="id">Duration (ms)</label>
      <input
        :id="id"
        :value="Math.round((anim.duration ?? 0.2) * 1000)"
        type="number"
        step="50"
        min="50"
        max="1000"
        class="field field-sm !w-28"
        @input="patch({ duration: parseInt(($event.target as HTMLInputElement).value) / 1000 })"
      />
    </div>
  </div>
</template>
