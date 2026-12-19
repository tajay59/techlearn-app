<script setup lang="ts">
import { ref } from 'vue'
import type { ResponsiveValue } from '@/types/blocks/textConfig'
import type { Breakpoint } from '@/types/blocks/textConfig'

const props = defineProps<{
  modelValue: ResponsiveValue<string> | undefined
  label?: string
  placeholder?: string
  hint?: string
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: ResponsiveValue<string>): void
}>()

const BREAKPOINTS: { key: Breakpoint; icon: string; title: string }[] = [
  { key: 'desktop', icon: 'desktop_windows', title: 'Desktop' },
  { key: 'tablet',  icon: 'tablet',          title: 'Tablet'  },
  { key: 'mobile',  icon: 'smartphone',       title: 'Mobile'  },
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
  <div class="space-y-1">
      <label v-if="label" class="text-[10px] text-gray-500 truncate leading-none shrink min-w-0">{{ label }}</label>
      <div class="flex items-center justify-between gap-3 min-w-0">    
        <VTextField
          :model-value="val(active)"
          :placeholder="inherited(active) || placeholder || '—'"
          density="compact"
          variant="solo-inverted"
          hide-details
          flat
          class="border rounded-xl border-neutral-300 overflow-hidden"
          @update:model-value="update(active, $event ?? '')"
        />
        <VBtnToggle
          v-model="active"
          mandatory
          density="compact"
          variant="outlined"
          divided
          rounded="sm"
          :class="!label && 'ml-auto'"
        >
          <VBtn
            v-for="bp in BREAKPOINTS"
            :key="bp.key"
            :value="bp.key"
            :title="bp.title"
            size="x-small"
            variant="text"
            class="px-1!"
          >
            <AppIcon :icon="bp.icon" class="text-[13px]!" />
          </VBtn>
        </VBtnToggle>
      </div>
      <p v-if="hint" class="text-[10px] text-gray-400">{{ hint }}</p>
  </div>
</template>
