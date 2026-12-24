<script setup lang="ts">
import { computed } from 'vue'
import type {
  EntranceAnimation,
  EntranceAnimationType,
  AnimationDirection,
  AnimationEasing,
  AnimationTrigger,
} from '@/types/blocks/textConfig'

const props = defineProps<{
  modelValue: EntranceAnimation | undefined
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: EntranceAnimation | undefined): void
}>()

const anim = computed<EntranceAnimation>(() => props.modelValue ?? {})

function patch(update: Partial<EntranceAnimation>) {
  emit('update:modelValue', { ...anim.value, ...update })
}

const TYPE_OPTIONS: { value: EntranceAnimationType; label: string; icon: string }[] = [
  { value: 'none', label: 'None', icon: 'block' },
  { value: 'fade', label: 'Fade', icon: 'opacity' },
  { value: 'slide', label: 'Slide', icon: 'move_up' },
  { value: 'zoom', label: 'Zoom', icon: 'zoom_in' },
  { value: 'blur', label: 'Blur', icon: 'blur_on' },
  { value: 'rotate', label: 'Rotate', icon: 'rotate_right' },
]

const DIRECTION_OPTIONS: { value: AnimationDirection; icon: string; label: string }[] = [
  { value: 'up', icon: 'arrow_upward', label: 'Up' },
  { value: 'down', icon: 'arrow_downward', label: 'Down' },
  { value: 'left', icon: 'arrow_back', label: 'Left' },
  { value: 'right', icon: 'arrow_forward', label: 'Right' },
]

const EASING_OPTIONS: { value: AnimationEasing; label: string }[] = [
  { value: 'ease', label: 'Ease' },
  { value: 'ease-in', label: 'Ease In' },
  { value: 'ease-out', label: 'Ease Out' },
  { value: 'ease-in-out', label: 'Ease In-Out' },
  { value: 'linear', label: 'Linear' },
  { value: 'spring', label: 'Spring' },
  { value: 'bounce', label: 'Bounce' },
]

const activeType = computed(() => anim.value.type ?? 'none')
const showDirection = computed(() => ['slide', 'zoom', 'blur'].includes(activeType.value))
const isNone = computed(() => activeType.value === 'none')
</script>

<template>
  <div class="space-y-3">
    <!-- Type grid -->
    <div class="grid grid-cols-3 gap-1.5">
      <button
        v-for="t in TYPE_OPTIONS"
        :key="t.value"
        class="h-[52px] flex flex-col items-center justify-center gap-1 rounded-lg border text-[10px] font-medium transition-all"
        :class="
          activeType === t.value
            ? 'bg-blue-50 border-blue-400 text-blue-600 border-2'
            : 'bg-white border-gray-200 text-gray-500 hover:border-gray-300'
        "
        @click="patch({ type: t.value })"
      >
        <AppIcon :icon="t.icon" class="!text-[18px]" />
        {{ t.label }}
      </button>
    </div>

    <template v-if="!isNone">
      <!-- Direction arrows -->
      <div v-if="showDirection" class="space-y-1">
        <label class="corner-label uppercase tracking-wide">Direction</label>
        <div class="flex gap-1">
          <button
            v-for="d in DIRECTION_OPTIONS"
            :key="d.value"
            :title="d.label"
            class="w-8 h-8 flex items-center justify-center rounded-lg border transition-all"
            :class="
              (anim.direction ?? 'up') === d.value
                ? 'border-blue-400 bg-blue-50 text-blue-600'
                : 'border-gray-200 bg-white text-gray-500 hover:border-gray-300'
            "
            @click="patch({ direction: d.value })"
          >
            <AppIcon :icon="d.icon" class="!text-[18px]" />
          </button>
        </div>
      </div>

      <!-- Trigger segmented control -->
      <div class="space-y-1">
        <label class="corner-label uppercase tracking-wide">Trigger</label>
        <div class="flex p-1 bg-gray-100 rounded-lg">
          <button
            class="flex-1 py-1 text-[10px] rounded-md transition-all"
            :class="
              (anim.trigger ?? 'onLoad') === 'onLoad'
                ? 'bg-white shadow-sm font-semibold text-gray-700'
                : 'text-gray-400'
            "
            @click="patch({ trigger: 'onLoad' as AnimationTrigger })"
          >
            On load
          </button>
          <button
            class="flex-1 py-1 text-[10px] rounded-md transition-all"
            :class="
              anim.trigger === 'onScroll'
                ? 'bg-white shadow-sm font-semibold text-gray-700'
                : 'text-gray-400'
            "
            @click="patch({ trigger: 'onScroll' as AnimationTrigger })"
          >
            On scroll
          </button>
        </div>
      </div>

      <!-- Delay / Duration / Easing -->
      <div class="grid grid-cols-3 gap-1.5">
        <div class="space-y-1">
          <label class="corner-label">Delay</label>
          <div class="relative">
            <input
              :value="anim.delay ?? 0"
              type="number"
              step="0.1"
              min="0"
              max="5"
              class="sid-input pr-5"
              @input="patch({ delay: parseFloat(($event.target as HTMLInputElement).value) })"
            />
            <span class="unit-label">s</span>
          </div>
        </div>
        <div class="space-y-1">
          <label class="corner-label">Duration</label>
          <div class="relative">
            <input
              :value="anim.duration ?? 0.6"
              type="number"
              step="0.1"
              min="0.1"
              max="5"
              class="sid-input pr-5"
              @input="patch({ duration: parseFloat(($event.target as HTMLInputElement).value) })"
            />
            <span class="unit-label">s</span>
          </div>
        </div>
        <div class="space-y-1">
          <label class="corner-label">Easing</label>
          <select
            :value="anim.easing ?? 'ease'"
            class="sid-input bg-gray-50"
            @change="
              patch({ easing: ($event.target as HTMLSelectElement).value as AnimationEasing })
            "
          >
            <option v-for="o in EASING_OPTIONS" :key="o.value" :value="o.value">
              {{ o.label }}
            </option>
          </select>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.sid-input {
  width: 100%;
  padding: 0.3rem 0.5rem;
  border-radius: var(--brand-radius);
  border: 1px solid #e5e7eb;
  font-size: 0.75rem;
  outline: none;
  transition: border-color 0.15s;
}
.sid-input:focus {
  border-color: #60a5fa;
  box-shadow: 0 0 0 2px #dbeafe;
}
.corner-label {
  display: block;
  font-size: 0.625rem;
  color: #6b7280;
  margin-bottom: 0.125rem;
}
.unit-label {
  position: absolute;
  right: 0.375rem;
  top: 50%;
  transform: translateY(-50%);
  font-size: 0.625rem;
  color: #9ca3af;
  pointer-events: none;
}
</style>
