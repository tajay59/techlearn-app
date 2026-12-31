<script setup lang="ts">
// A linear gradient: its angle, up to four colour stops, or CSS written by hand.
import { computed, ref } from 'vue'

export interface GradientStop {
  color: string
  position: number
}

const props = defineProps<{ stops: GradientStop[]; angle: number; raw: string }>()
const emit = defineEmits<{
  stops: [value: GradientStop[]]
  angle: [value: number]
  raw: [value: string]
}>()

const rawOpen = ref(false)
const css = computed(
  () =>
    `linear-gradient(${props.angle}deg, ${props.stops.map(s => `${s.color} ${s.position}%`).join(', ')})`,
)

// As on a compass; the middle shows the angle.
const DIRECTIONS = [315, 0, 45, 270, null, 90, 225, 180, 135]

function setStop(index: number, key: 'color' | 'position', value: string | number) {
  emit(
    'stops',
    props.stops.map((s, i) => (i === index ? { ...s, [key]: value } : { ...s })),
  )
}

function addStop() {
  const stops = props.stops
  if (stops.length >= 4) return
  const mid = Math.round((stops[stops.length - 2].position + stops[stops.length - 1].position) / 2)
  emit('stops', [
    ...stops.slice(0, -1),
    { color: '#ffffff', position: mid },
    stops[stops.length - 1],
  ])
}

function removeStop(index: number) {
  if (props.stops.length <= 2) return
  emit(
    'stops',
    props.stops.filter((_, i) => i !== index),
  )
}
</script>

<template>
  <div class="space-y-4">
    <div class="relative h-12 rounded-brand border border-b-border" :style="{ background: css }">
      <span
        v-for="(stop, i) in stops"
        :key="i"
        class="absolute -bottom-1.5 size-3 -translate-x-1/2 rounded-full border-2 border-b-card outline-1 outline-b-subtle"
        :style="{ left: `${stop.position}%`, backgroundColor: stop.color }"
      />
    </div>

    <div class="flex items-center gap-4">
      <div class="grid shrink-0 grid-cols-3 gap-0.5">
        <template v-for="(direction, i) in DIRECTIONS" :key="i">
          <span
            v-if="direction === null"
            class="grid size-7 place-items-center font-mono text-[12px] text-b-muted"
            >{{ angle }}°</span
          >
          <button
            v-else
            type="button"
            class="insp-cell size-7"
            :aria-pressed="angle === direction"
            :title="`${direction}°`"
            @click="emit('angle', direction)"
          >
            <AppIcon
              icon="arrow_upward"
              size="14"
              :style="{ transform: `rotate(${direction}deg)` }"
            />
          </button>
        </template>
      </div>
      <VTextField
        :model-value="String(angle)"
        type="number"
        aria-label="Angle"
        suffix="°"
        @update:model-value="v => emit('angle', Number(v))"
      />
    </div>

    <div>
      <div class="mb-2 flex items-center justify-between">
        <div class="insp-label !mb-0">Color stops</div>
        <button v-if="stops.length < 4" type="button" class="insp-action" @click="addStop">
          + Add stop
        </button>
      </div>
      <div class="space-y-2">
        <div v-for="(stop, i) in stops" :key="i" class="flex items-center gap-2">
          <input
            type="color"
            class="insp-swatch"
            :value="stop.color"
            :aria-label="`Color of stop ${i + 1}`"
            @input="setStop(i, 'color', ($event.target as HTMLInputElement).value)"
          />
          <VTextField
            :model-value="stop.color"
            class="min-w-0 flex-1 font-mono"
            placeholder="#000000"
            :aria-label="`Color of stop ${i + 1}`"
            @update:model-value="v => setStop(i, 'color', v ?? '')"
          />
          <VSlider
            :model-value="stop.position"
            :min="0"
            :max="100"
            :step="1"
            class="!w-20 flex-none"
            :aria-label="`Position of stop ${i + 1}`"
            @update:model-value="v => setStop(i, 'position', Number(v))"
          />
          <span class="insp-value w-9">{{ stop.position }}%</span>
          <button
            v-if="stops.length > 2"
            type="button"
            class="btn-icon !size-6"
            title="Remove stop"
            :aria-label="`Remove stop ${i + 1}`"
            @click="removeStop(i)"
          >
            <AppIcon icon="close" size="14" />
          </button>
        </div>
      </div>
    </div>

    <div>
      <button
        type="button"
        class="insp-action"
        :aria-expanded="rawOpen"
        @click="rawOpen = !rawOpen"
      >
        <AppIcon :icon="rawOpen ? 'expand_more' : 'chevron_right'" size="16" />Raw CSS
      </button>
      <VTextField
        v-if="rawOpen"
        :model-value="raw"
        class="mt-1.5 font-mono"
        aria-label="Raw CSS"
        placeholder="linear-gradient(135deg, #1e1b4b, #4c1d95)"
        @update:model-value="v => emit('raw', v ?? '')"
      />
    </div>
  </div>
</template>
