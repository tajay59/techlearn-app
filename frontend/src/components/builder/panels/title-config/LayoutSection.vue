<script setup lang="ts">
// The space around a title and its size; the rest shows in the advanced mode.
import type { LayoutConfig, Overflow, Position } from '@/types/blocks/textConfig'
import ChoiceBar from '../parts/ChoiceBar.vue'
import ResponsiveInput from './ResponsiveInput.vue'

const props = defineProps<{ layout: LayoutConfig; advanced: boolean }>()
const emit = defineEmits<{ patch: [update: Partial<LayoutConfig>]; more: [] }>()

const SIDES = ['Top', 'Right', 'Bottom', 'Left'] as const
const side = (box: 'margin' | 'padding', name: (typeof SIDES)[number]) => `${box}${name}` as const

const POSITION_OPTIONS: { label: string; value: Position }[] = [
  { label: 'Static', value: 'static' },
  { label: 'Relative', value: 'relative' },
  { label: 'Absolute', value: 'absolute' },
  { label: 'Sticky', value: 'sticky' },
]
const OVERFLOW_OPTIONS: { label: string; value: Overflow }[] = [
  { label: 'Visible', value: 'visible' },
  { label: 'Hidden', value: 'hidden' },
  { label: 'Scroll', value: 'scroll' },
  { label: 'Auto', value: 'auto' },
]
</script>

<template>
  <div class="space-y-4">
    <div v-for="box in ['margin', 'padding'] as const" :key="box">
      <div class="text-[13px] font-medium capitalize text-b-ink2">{{ box }}</div>
      <div class="mt-1 grid grid-cols-4 gap-2">
        <div v-for="name in SIDES" :key="name">
          <div class="insp-label">{{ name }}</div>
          <VTextField
            :model-value="props.layout[side(box, name)] ?? ''"
            :aria-label="`${box} ${name.toLowerCase()}`"
            placeholder="0px"
            class="insp-tight"
            @update:model-value="emit('patch', { [side(box, name)]: $event || undefined })"
          />
        </div>
      </div>
    </div>

    <ResponsiveInput
      :model-value="layout.width"
      label="Width"
      placeholder="100%"
      @update:model-value="emit('patch', { width: $event })"
    />

    <button v-if="!advanced" type="button" class="insp-action" @click="emit('more')">
      Show more
      <AppIcon icon="expand_more" size="16" />
    </button>
    <template v-else>
      <ResponsiveInput
        :model-value="layout.height"
        label="Height"
        placeholder="auto"
        @update:model-value="emit('patch', { height: $event })"
      />
      <div class="grid grid-cols-2 gap-3">
        <VTextField
          :model-value="layout.minWidth ?? ''"
          label="Min W"
          @update:model-value="emit('patch', { minWidth: $event || undefined })"
        />
        <VTextField
          :model-value="layout.maxWidth?.desktop ?? ''"
          label="Max W"
          placeholder="none"
          @update:model-value="emit('patch', { maxWidth: { desktop: $event || undefined } })"
        />
        <VTextField
          :model-value="layout.minHeight ?? ''"
          label="Min H"
          @update:model-value="emit('patch', { minHeight: $event || undefined })"
        />
        <VTextField
          :model-value="layout.maxHeight?.desktop ?? ''"
          label="Max H"
          placeholder="none"
          @update:model-value="emit('patch', { maxHeight: { desktop: $event || undefined } })"
        />
      </div>
      <div>
        <div class="insp-label">Position</div>
        <ChoiceBar
          :model-value="layout.position ?? 'static'"
          label="Position"
          :options="POSITION_OPTIONS"
          @update:model-value="emit('patch', { position: $event })"
        />
      </div>
      <VNumberInput
        :model-value="layout.zIndex ?? null"
        label="Z-index"
        :min="-999"
        :max="9999"
        control-variant="split"
        @update:model-value="emit('patch', { zIndex: $event ?? undefined })"
      />
      <div>
        <div class="insp-label">Overflow</div>
        <ChoiceBar
          :model-value="layout.overflow ?? 'visible'"
          label="Overflow"
          :options="OVERFLOW_OPTIONS"
          @update:model-value="emit('patch', { overflow: $event })"
        />
      </div>
    </template>
  </div>
</template>
