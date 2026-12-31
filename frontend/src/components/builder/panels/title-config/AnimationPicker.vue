<script setup lang="ts">
import { computed, useId } from 'vue'
import type {
  EntranceAnimation,
  EntranceAnimationType,
  AnimationDirection,
  AnimationEasing,
  AnimationTrigger,
} from '@/types/blocks/textConfig'
import ChoiceBar from '../parts/ChoiceBar.vue'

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

const TRIGGER_OPTIONS: { value: AnimationTrigger; label: string }[] = [
  { value: 'onLoad', label: 'On load' },
  { value: 'onScroll', label: 'On scroll' },
]
const id = useId()
</script>

<template>
  <div class="space-y-4">
    <ChoiceBar
      :model-value="activeType"
      label="Entrance animation"
      :options="TYPE_OPTIONS"
      :columns="3"
      @update:model-value="patch({ type: $event })"
    />
    <template v-if="!isNone">
      <div v-if="showDirection">
        <div class="insp-label">Direction</div>
        <ChoiceBar
          :model-value="anim.direction ?? 'up'"
          label="Direction"
          :options="DIRECTION_OPTIONS"
          icons-only
          @update:model-value="patch({ direction: $event })"
        />
      </div>
      <div>
        <div class="insp-label">Trigger</div>
        <ChoiceBar
          :model-value="anim.trigger ?? 'onLoad'"
          label="Trigger"
          :options="TRIGGER_OPTIONS"
          @update:model-value="patch({ trigger: $event })"
        />
      </div>
      <div class="grid grid-cols-3 gap-2">
        <div>
          <label class="insp-label" :for="`${id}-delay`">Delay (s)</label>
          <input
            :id="`${id}-delay`"
            :value="anim.delay ?? 0"
            type="number"
            step="0.1"
            min="0"
            max="5"
            class="field field-sm"
            @input="patch({ delay: parseFloat(($event.target as HTMLInputElement).value) })"
          />
        </div>
        <div>
          <label class="insp-label" :for="`${id}-duration`">Duration (s)</label>
          <input
            :id="`${id}-duration`"
            :value="anim.duration ?? 0.6"
            type="number"
            step="0.1"
            min="0.1"
            max="5"
            class="field field-sm"
            @input="patch({ duration: parseFloat(($event.target as HTMLInputElement).value) })"
          />
        </div>
        <div>
          <label class="insp-label" :for="`${id}-easing`">Easing</label>
          <select
            :id="`${id}-easing`"
            :value="anim.easing ?? 'ease'"
            class="field field-sm"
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
