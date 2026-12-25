<script setup lang="ts">
// The colour laid over a background picture or video, so that text stays readable.
import ColorAlphaPicker from '@/components/shared/ColorAlphaPicker.vue'

defineProps<{ color: string; opacity: number }>()
defineEmits<{ color: [value: string]; opacity: [value: number] }>()
</script>

<template>
  <div class="space-y-3">
    <div>
      <div class="insp-label">Overlay color</div>
      <ColorAlphaPicker
        :model-value="color"
        label="Overlay color"
        placeholder="#000000"
        @update:model-value="v => $emit('color', v)"
      />
    </div>
    <div>
      <div class="insp-label">Overlay opacity</div>
      <div class="flex items-center gap-3">
        <VSlider
          :model-value="opacity * 100"
          :min="0"
          :max="100"
          :step="5"
          class="flex-1"
          aria-label="Overlay opacity"
          @update:model-value="v => $emit('opacity', (v as number) / 100)"
        />
        <span class="insp-value w-9">{{ Math.round(opacity * 100) }}%</span>
      </div>
    </div>
  </div>
</template>
