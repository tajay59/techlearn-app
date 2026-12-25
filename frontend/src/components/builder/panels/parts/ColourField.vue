<script setup lang="ts">
// A colour as text (any CSS colour), with the browser's picker beside it.
const props = defineProps<{ label: string; placeholder?: string; picker: string }>()
const colour = defineModel<string | undefined>()
const emit = defineEmits<{ pick: [colour: string] }>()

function pick(e: Event) {
  emit('pick', (e.target as HTMLInputElement).value)
}
</script>

<template>
  <div class="flex items-center gap-2">
    <VTextField
      :model-value="colour ?? ''"
      :aria-label="props.label"
      :placeholder="placeholder"
      class="font-mono"
      @update:model-value="v => (colour = v || undefined)"
    />
    <input
      :value="picker"
      type="color"
      class="insp-swatch"
      :aria-label="`${props.label}, picker`"
      @change="pick"
    />
  </div>
</template>
