<script setup lang="ts">
import { ref } from 'vue'
import type { ResponsiveValue } from '@/types/blocks/textConfig'
import type { Breakpoint } from '@/types/blocks/textConfig'
import ChoiceBar from '../parts/ChoiceBar.vue'

const props = defineProps<{
  modelValue: ResponsiveValue<string> | undefined
  label?: string
  placeholder?: string
  hint?: string
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: ResponsiveValue<string>): void
}>()

const BREAKPOINTS: { value: Breakpoint; icon: string; label: string }[] = [
  { value: 'desktop', icon: 'desktop_windows', label: 'Desktop' },
  { value: 'tablet', icon: 'tablet', label: 'Tablet' },
  { value: 'mobile', icon: 'smartphone', label: 'Mobile' },
]

const active = ref<Breakpoint>('desktop')

function val(bp: Breakpoint): string {
  return props.modelValue?.[bp] ?? ''
}

function inherited(bp: Breakpoint): string {
  if (bp === 'mobile') return props.modelValue?.tablet ?? props.modelValue?.desktop ?? ''
  if (bp === 'tablet') return props.modelValue?.desktop ?? ''
  return ''
}

function update(bp: Breakpoint, raw: string) {
  const next: ResponsiveValue<string> = { ...(props.modelValue ?? {}) }
  if (raw === '') {
    delete next[bp]
  } else {
    next[bp] = raw
  }
  emit('update:modelValue', next)
}
</script>

<template>
  <div>
    <div v-if="label" class="insp-label">{{ label }}</div>
    <div class="flex items-center gap-2">
      <VTextField
        :model-value="val(active)"
        :placeholder="inherited(active) || placeholder || '—'"
        :aria-label="`${label ?? 'Value'}, ${active}`"
        @update:model-value="update(active, $event ?? '')"
      />
      <ChoiceBar
        v-model="active"
        class="w-28 shrink-0"
        :label="`${label ?? 'Value'}: screen size`"
        :options="BREAKPOINTS"
        icons-only
      />
    </div>
    <p v-if="hint" class="insp-hint">{{ hint }}</p>
  </div>
</template>
