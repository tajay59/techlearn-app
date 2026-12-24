<!-- The font of a block or one of its parts. A font TechLearn no longer offers
     stays visible here, flagged, until the author chooses another. -->
<template>
  <div>
    <VAutocomplete
      :model-value="modelValue || null"
      :items="items"
      item-title="label"
      item-value="value"
      :label="label"
      :aria-label="label ? undefined : 'Font family'"
      :aria-describedby="dropped ? noteId : undefined"
      density="compact"
      variant="solo-inverted"
      flat
      hide-details
      clearable
      class="border rounded-xl border-neutral-300 overflow-hidden"
      :placeholder="placeholder"
      @update:model-value="emit('update:modelValue', $event ?? '')"
    >
      <template #item="{ props: itemProps, item }">
        <VListItem v-bind="itemProps" :style="item.value ? { fontFamily: item.value } : {}" />
      </template>
    </VAutocomplete>
    <p v-if="dropped" :id="noteId" class="mt-1.5 flex gap-1.5 text-xs text-st-warning">
      <AppIcon icon="warning_outline" size="16" class="flex-none" />
      <span>{{ dropped }} is no longer offered, so readers see a standard font instead.</span>
    </p>
  </div>
</template>

<script setup lang="ts">
import { computed, useId } from 'vue'
import { FONT_OPTIONS, droppedFont } from '@/utils/tutorialFonts'

const props = defineProps<{ modelValue?: string | null; placeholder: string; label?: string }>()
const emit = defineEmits<{ (e: 'update:modelValue', value: string): void }>()

const noteId = useId()
const dropped = computed(() => droppedFont(props.modelValue))
const items = computed(() =>
  dropped.value
    ? [{ label: dropped.value, value: props.modelValue ?? '' }, ...FONT_OPTIONS]
    : FONT_OPTIONS,
)
</script>
