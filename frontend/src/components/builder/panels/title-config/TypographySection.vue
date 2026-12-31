<script setup lang="ts">
// The font of a title: family, weight, sizes, colour and alignment.
import { computed, ref } from 'vue'
import type { FontStyle, TextAlignment, TypographyConfig } from '@/types/blocks/textConfig'
import { VARIABLE_FONT_AXES } from '@/types/blocks/textConfig'
import { WEIGHT_OPTIONS } from '@/composables/useBlockPanel'
import type { ContrastResult } from '@/utils/accessibilityChecks'
import FontField from '../FontField.vue'
import ChoiceBar from '../parts/ChoiceBar.vue'
import ColourField from '../parts/ColourField.vue'
import ResponsiveInput from './ResponsiveInput.vue'
import TextShadowInput from './TextShadowInput.vue'
import { applyColorOpacity, colorToBaseHex, INHERITED_TEXT, opacityOf } from './colour'

const props = defineProps<{
  typo: TypographyConfig
  contrast: ContrastResult
  /** Large text may have less contrast (WCAG 1.4.3). */
  large: boolean
}>()
const emit = defineEmits<{ patch: [update: Partial<TypographyConfig>] }>()

const showMore = ref(false)
const family = computed(() =>
  (props.typo.fontFamily ?? '').split(',')[0].replace(/['"`]/g, '').trim(),
)
const weightAxis = computed(() => VARIABLE_FONT_AXES[family.value]?.wght)
const opacity = computed(() => opacityOf(props.typo.color))

const ALIGNMENT_OPTIONS: { value: TextAlignment; label: string; icon: string }[] = [
  { value: 'left', label: 'Left', icon: 'format_align_left' },
  { value: 'center', label: 'Centre', icon: 'format_align_center' },
  { value: 'right', label: 'Right', icon: 'format_align_right' },
  { value: 'justify', label: 'Justified', icon: 'format_align_justify' },
]
const FONT_STYLE_OPTIONS: { label: string; value: FontStyle }[] = [
  { label: 'Normal', value: 'normal' },
  { label: 'Italic', value: 'italic' },
  { label: 'Oblique', value: 'oblique' },
]
</script>

<template>
  <div class="space-y-4">
    <FontField
      :model-value="typo.fontFamily"
      label="Font family"
      placeholder="Default"
      @update:model-value="emit('patch', { fontFamily: $event || undefined })"
    />
    <div class="flex items-center gap-2">
      <VSelect
        :model-value="typo.fontWeight ?? null"
        :items="WEIGHT_OPTIONS"
        item-title="label"
        item-value="value"
        label="Font weight"
        placeholder="Default"
        clearable
        @update:model-value="emit('patch', { fontWeight: $event || undefined })"
      />
      <span
        class="w-9 shrink-0 text-center text-[17px] text-b-ink"
        :style="{ fontFamily: typo.fontFamily, fontWeight: typo.fontWeight }"
        aria-hidden="true"
        >Aa</span
      >
    </div>

    <div v-if="weightAxis">
      <div class="flex justify-between">
        <span class="insp-label">Variable weight ({{ family }})</span>
        <span class="insp-value">{{ typo.variableFontAxes?.wght ?? weightAxis[2] }}</span>
      </div>
      <VSlider
        :model-value="typo.variableFontAxes?.wght ?? weightAxis[2]"
        :min="weightAxis[0]"
        :max="weightAxis[1]"
        :step="1"
        aria-label="Variable weight"
        @update:model-value="
          emit('patch', {
            variableFontAxes: { ...(typo.variableFontAxes ?? {}), wght: $event as number },
          })
        "
      />
    </div>

    <ResponsiveInput
      label="Font size"
      :model-value="typo.fontSize"
      placeholder="2rem"
      @update:model-value="emit('patch', { fontSize: $event })"
    />
    <ResponsiveInput
      label="Line height"
      :model-value="typo.lineHeight"
      placeholder="1.2"
      @update:model-value="emit('patch', { lineHeight: $event })"
    />
    <ResponsiveInput
      label="Letter spacing"
      :model-value="typo.letterSpacing"
      placeholder="0em"
      @update:model-value="emit('patch', { letterSpacing: $event })"
    />

    <div>
      <div class="insp-label">Color</div>
      <ColourField
        :model-value="typo.color"
        label="Text color"
        placeholder="inherit"
        :picker="colorToBaseHex(typo.color)"
        @update:model-value="emit('patch', { color: $event })"
        @pick="emit('patch', { color: applyColorOpacity($event, opacity) })"
      />
      <p role="status" class="text-[12.5px] text-st-danger">
        <template v-if="contrast.level === 'fail'">
          <AppIcon icon="warning" class="mr-1 text-[14px]" aria-hidden="true" />Hard to read here:
          {{ contrast.ratio?.toFixed(1) }}:1. Aim for {{ large ? '3' : '4.5' }}:1 or more.
        </template>
      </p>
      <div class="mt-3 flex justify-between">
        <span class="insp-label">Opacity</span>
        <span class="insp-value">{{ opacity }}%</span>
      </div>
      <VSlider
        :model-value="opacity"
        :min="0"
        :max="100"
        :step="1"
        aria-label="Text opacity"
        @update:model-value="
          emit('patch', {
            color: applyColorOpacity(typo.color || INHERITED_TEXT, $event as number),
          })
        "
      />
    </div>

    <div>
      <div class="insp-label">Alignment</div>
      <ChoiceBar
        :model-value="typo.alignment?.desktop ?? 'left'"
        label="Alignment"
        :options="ALIGNMENT_OPTIONS"
        icons-only
        @update:model-value="
          emit('patch', { alignment: { ...(typo.alignment ?? {}), desktop: $event } })
        "
      />
    </div>

    <button
      type="button"
      class="insp-action"
      :aria-expanded="showMore"
      @click="showMore = !showMore"
    >
      Advanced typography
      <AppIcon :icon="showMore ? 'expand_less' : 'expand_more'" size="16" />
    </button>
    <div v-if="showMore" class="insp-part space-y-4">
      <div>
        <div class="insp-label">Font style</div>
        <ChoiceBar
          :model-value="typo.fontStyle ?? 'normal'"
          label="Font style"
          :options="FONT_STYLE_OPTIONS"
          @update:model-value="emit('patch', { fontStyle: $event })"
        />
      </div>
      <VTextField
        :model-value="typo.textDecoration ?? ''"
        label="Text decoration"
        placeholder="none"
        @update:model-value="emit('patch', { textDecoration: $event || undefined })"
      />
      <ResponsiveInput
        label="Word spacing"
        :model-value="typo.wordSpacing"
        placeholder="0em"
        @update:model-value="emit('patch', { wordSpacing: $event })"
      />
      <TextShadowInput
        :model-value="typo.textShadow"
        @update:model-value="emit('patch', { textShadow: $event })"
      />
      <div>
        <div class="insp-label">Text stroke</div>
        <div class="flex items-center gap-2">
          <VTextField
            :model-value="typo.textStroke?.width ?? ''"
            aria-label="Text stroke width"
            placeholder="0px"
            @update:model-value="
              emit('patch', {
                textStroke: { ...(typo.textStroke ?? { color: '#000' }), width: $event },
              })
            "
          />
          <input
            :value="typo.textStroke?.color || '#000000'"
            type="color"
            class="insp-swatch"
            aria-label="Text stroke color"
            @change="
              emit('patch', {
                textStroke: {
                  ...(typo.textStroke ?? { width: '1px' }),
                  color: ($event.target as HTMLInputElement).value,
                },
              })
            "
          />
        </div>
      </div>
    </div>
  </div>
</template>
