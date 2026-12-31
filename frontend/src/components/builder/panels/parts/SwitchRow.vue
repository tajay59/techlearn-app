<script setup lang="ts">
// A setting that is on or off: what it does, and the switch at the end of the line.
defineProps<{ label: string; on: boolean; hint?: string }>()
defineEmits<{ change: [on: boolean] }>()
</script>

<template>
  <div class="insp-row">
    <div class="min-w-0">
      <div class="insp-name">{{ label }}</div>
      <div v-if="hint" class="insp-hint">{{ hint }}</div>
    </div>
    <VSwitch
      :model-value="on"
      :aria-label="label"
      @update:model-value="v => $emit('change', v as boolean)"
    />
  </div>
</template>
