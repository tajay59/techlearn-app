<script setup lang="ts">
// A border's width, style, colour and corners.
import ColorAlphaPicker from '@/components/shared/ColorAlphaPicker.vue'

type Part = 'width' | 'style' | 'color' | 'radius'
defineProps<{
  value: (part: Part) => string
  set: (part: Part, value: string) => void
  colorPlaceholder?: string
  radiusPlaceholder?: string
  radiusLabel?: string
}>()

const STYLES = [
  { label: 'Solid', value: 'solid' },
  { label: 'Dashed', value: 'dashed' },
  { label: 'Dotted', value: 'dotted' },
  { label: 'Double', value: 'double' },
  { label: 'None', value: 'none' },
]
</script>

<template>
  <div class="space-y-3">
    <div class="insp-group">Border</div>
    <div class="grid grid-cols-2 gap-3">
      <div>
        <div class="insp-label">Width</div>
        <VTextField
          :model-value="value('width')"
          placeholder="0px"
          aria-label="Border width"
          @update:model-value="v => set('width', v ?? '')"
        />
      </div>
      <div>
        <div class="insp-label">Style</div>
        <VSelect
          :model-value="value('style') || 'solid'"
          :items="STYLES"
          item-title="label"
          item-value="value"
          aria-label="Border style"
          @update:model-value="v => set('style', v ?? '')"
        />
      </div>
      <div class="col-span-2">
        <div class="insp-label">Color</div>
        <ColorAlphaPicker
          :model-value="value('color')"
          label="Border color"
          :placeholder="colorPlaceholder ?? '#000000'"
          @update:model-value="v => set('color', v)"
        />
      </div>
      <div class="col-span-2">
        <div class="insp-label">{{ radiusLabel ?? 'Border radius' }}</div>
        <VTextField
          :model-value="value('radius')"
          :placeholder="radiusPlaceholder ?? '0px'"
          aria-label="Border radius"
          @update:model-value="v => set('radius', v ?? '')"
        />
      </div>
    </div>
  </div>
</template>
