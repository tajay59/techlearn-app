<template>
  <div class="color-alpha-picker">
    <!-- Row 1: swatch + hex input -->
    <div class="flex gap-1 items-center">
      <input
        :value="hexPart"
        type="color"
        class="w-8 h-8 rounded cursor-pointer border border-gray-200 shrink-0"
        @input="onHexInput(($event.target as HTMLInputElement).value)"
      />
      <VTextField
        :model-value="modelValue ?? ''"
        density="compact"
        variant="solo-inverted"
        flat
        hide-details
        class="border rounded-xl border-neutral-300 overflow-hidden flex-1"
        :placeholder="placeholder"
        @update:model-value="v => emit('update:modelValue', v ?? '')"
      />
    </div>
    <!-- Row 2: opacity slider -->
    <div class="flex items-center gap-2 mt-1.5">
      <span class="text-[10px] text-gray-400 shrink-0 w-12">Opacity</span>
      <VSlider
        :model-value="alphaPct"
        :min="0"
        :max="100"
        :step="1"
        density="compact"
        hide-details
        color="primary"
        class="flex-1"
        @update:model-value="onAlphaSlider"
      />
      <span class="text-[10px] font-mono text-gray-500 w-8 text-right shrink-0"
        >{{ alphaPct }}%</span
      >
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  modelValue?: string
  placeholder?: string
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', v: string): void
}>()

// Parse any css color string into { hex, alpha }
function parse(v: string | undefined): { hex: string; alpha: number } {
  if (!v) return { hex: '#000000', alpha: 1 }

  // rgba(r, g, b, a)
  const rgba = v.match(/rgba?\(\s*([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\s*\)/)
  if (rgba) {
    const r = Math.round(Number(rgba[1])).toString(16).padStart(2, '0')
    const g = Math.round(Number(rgba[2])).toString(16).padStart(2, '0')
    const b = Math.round(Number(rgba[3])).toString(16).padStart(2, '0')
    return { hex: `#${r}${g}${b}`, alpha: rgba[4] !== undefined ? Number(rgba[4]) : 1 }
  }

  // #rrggbbaa
  if (/^#[0-9a-fA-F]{8}$/.test(v)) {
    return { hex: v.slice(0, 7), alpha: parseInt(v.slice(7, 9), 16) / 255 }
  }

  // #rrggbb or named
  return { hex: v.startsWith('#') && v.length === 7 ? v : '#000000', alpha: 1 }
}

function toRgba(hex: string, alpha: number): string {
  const r = parseInt(hex.slice(1, 3), 16)
  const g = parseInt(hex.slice(3, 5), 16)
  const b = parseInt(hex.slice(5, 7), 16)
  const a = Math.round(alpha * 100) / 100
  return a >= 1 ? hex : `rgba(${r}, ${g}, ${b}, ${a})`
}

const parsed = computed(() => parse(props.modelValue))
const hexPart = computed(() => parsed.value.hex)
const alphaPct = computed(() => Math.round(parsed.value.alpha * 100))

function onHexInput(hex: string) {
  emit('update:modelValue', toRgba(hex, parsed.value.alpha))
}

function onAlphaSlider(pct: number | number[]) {
  const alpha = (Array.isArray(pct) ? pct[0] : pct) / 100
  emit('update:modelValue', toRgba(parsed.value.hex, alpha))
}
</script>
