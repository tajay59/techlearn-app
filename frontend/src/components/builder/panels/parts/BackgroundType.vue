<script setup lang="ts">
// What lies behind a block: a colour, a gradient, a picture or a video.
const props = defineProps<{ type: string; noVideo?: boolean }>()
defineEmits<{ change: [type: 'solid' | 'gradient' | 'image' | 'video'] }>()
const TYPES = (['solid', 'gradient', 'image', 'video'] as const).filter(
  t => t !== 'video' || !props.noVideo,
)
</script>

<template>
  <div class="insp-toggle" role="group" aria-label="Background">
    <button
      v-for="t in TYPES"
      :key="t"
      type="button"
      class="capitalize"
      :aria-pressed="type === t"
      @click="$emit('change', t)"
    >
      {{ t }}
    </button>
  </div>
</template>
