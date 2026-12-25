<script setup lang="ts">
// The box behind a title: background, border, corners, opacity and blending.
import { ref } from 'vue'
import type { AppearanceConfig, BlendMode } from '@/types/blocks/textConfig'
import ColourField from '../parts/ColourField.vue'

defineProps<{ appearance: AppearanceConfig }>()
const emit = defineEmits<{ patch: [update: Partial<AppearanceConfig>] }>()

const radiusLinked = ref(true)
function setRadius(value: string) {
  emit('patch', {
    borderRadius: value,
    borderTopLeftRadius: undefined,
    borderTopRightRadius: undefined,
    borderBottomRightRadius: undefined,
    borderBottomLeftRadius: undefined,
  })
}
const CORNERS = [
  { key: 'borderTopLeftRadius', label: 'Top left' },
  { key: 'borderTopRightRadius', label: 'Top right' },
  { key: 'borderBottomLeftRadius', label: 'Bottom left' },
  { key: 'borderBottomRightRadius', label: 'Bottom right' },
] as const

const BLEND_MODE_OPTIONS = [
  'normal',
  'multiply',
  'screen',
  'overlay',
  'darken',
  'lighten',
  'color-dodge',
  'color-burn',
  'hard-light',
  'soft-light',
  'difference',
  'exclusion',
  'hue',
  'saturation',
  'color',
  'luminosity',
]
</script>

<template>
  <div class="space-y-4">
    <div>
      <div class="insp-label">Background</div>
      <ColourField
        :model-value="appearance.background"
        label="Background"
        placeholder="transparent"
        :picker="appearance.background || '#ffffff'"
        @update:model-value="emit('patch', { background: $event })"
        @pick="emit('patch', { background: $event })"
      />
    </div>
    <div>
      <div class="insp-label">Border</div>
      <div class="flex items-center gap-2">
        <VTextField
          :model-value="appearance.borderWidth ?? ''"
          aria-label="Border width"
          placeholder="0px"
          class="!w-20 !flex-none"
          @update:model-value="emit('patch', { borderWidth: $event || undefined })"
        />
        <VSelect
          :model-value="appearance.borderStyle ?? 'solid'"
          :items="['none', 'solid', 'dashed', 'dotted', 'double']"
          aria-label="Border style"
          @update:model-value="emit('patch', { borderStyle: $event || undefined })"
        />
        <input
          :value="appearance.borderColor || '#000000'"
          type="color"
          class="insp-swatch"
          aria-label="Border color"
          @change="emit('patch', { borderColor: ($event.target as HTMLInputElement).value })"
        />
      </div>
    </div>
    <div>
      <div class="flex items-center justify-between">
        <div class="insp-label">Border radius</div>
        <button
          type="button"
          class="insp-action"
          :title="radiusLinked ? 'One value for all corners' : 'A value for each corner'"
          @click="radiusLinked = !radiusLinked"
        >
          {{ radiusLinked ? 'All' : 'Individual' }}
        </button>
      </div>
      <VTextField
        v-if="radiusLinked"
        :model-value="appearance.borderRadius ?? ''"
        aria-label="Border radius"
        placeholder="0px"
        @update:model-value="setRadius($event)"
      />
      <div v-else class="grid grid-cols-2 gap-x-3 gap-y-2">
        <div v-for="c in CORNERS" :key="c.key">
          <div class="insp-label">{{ c.label }}</div>
          <VTextField
            :model-value="appearance[c.key] ?? ''"
            :aria-label="`${c.label} radius`"
            placeholder="0px"
            @update:model-value="emit('patch', { [c.key]: $event || undefined })"
          />
        </div>
      </div>
    </div>
    <div>
      <div class="flex justify-between">
        <span class="insp-label">Opacity</span>
        <span class="insp-value">{{ appearance.opacity ?? 100 }}%</span>
      </div>
      <VSlider
        :model-value="appearance.opacity ?? 100"
        :min="0"
        :max="100"
        :step="1"
        aria-label="Opacity"
        @update:model-value="emit('patch', { opacity: $event as number })"
      />
    </div>
    <VSelect
      :model-value="appearance.blendMode ?? 'normal'"
      :items="BLEND_MODE_OPTIONS"
      label="Blend mode"
      @update:model-value="emit('patch', { blendMode: $event as BlendMode })"
    />
  </div>
</template>
