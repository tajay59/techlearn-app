<script setup lang="ts">
// One of a hero's two buttons: where it leads and how it looks.
import { WEIGHT_OPTIONS } from '@/composables/useBlockPanel'
import ColorAlphaPicker from '@/components/shared/ColorAlphaPicker.vue'
import type { ElementStyle } from '@/types/tutorial'
import type { HeroProps } from '@/types/blocks/hero'
import AddressWarning from '../AddressWarning.vue'
import FontField from '../FontField.vue'
import BorderFields from '../parts/BorderFields.vue'
import SidesFields, { type Side } from '../parts/SidesFields.vue'
import SwitchRow from '../parts/SwitchRow.vue'

const props = defineProps<{
  which: 'cta' | 'cta2'
  p: HeroProps
  update: (key: keyof HeroProps, value: unknown) => void
}>()

const style = (key: keyof ElementStyle) =>
  ((props.p[`${props.which}Style`] as ElementStyle | undefined)?.[key] as string) ?? ''

function setStyle(key: keyof ElementStyle, value: string | null) {
  const name = `${props.which}Style` as const
  props.update(name, { ...(props.p[name] as ElementStyle), [key]: value ?? '' })
}

const BORDER = {
  width: 'borderWidth',
  style: 'borderStyle',
  color: 'borderColor',
  radius: 'borderRadius',
} as const

const sideKey = (name: 'padding' | 'margin', side: Side) =>
  (side === 'all' ? name : name + side[0].toUpperCase() + side.slice(1)) as keyof ElementStyle

const TEXT_FIELDS = [
  { key: 'lineHeight', label: 'Line height', placeholder: '1.25' },
  { key: 'letterSpacing', label: 'Letter spacing', placeholder: '0em' },
] as const
const SIZE_FIELDS = [
  { key: 'width', label: 'Width' },
  { key: 'height', label: 'Height' },
] as const
const ALIGN = ['left', 'center', 'right'] as const
</script>

<template>
  <div class="space-y-4">
    <div class="grid grid-cols-2 gap-3">
      <div>
        <div class="insp-label">Label</div>
        <VTextField
          :model-value="p[`${which}_label`] ?? ''"
          :placeholder="which === 'cta' ? 'Get started' : 'Learn more'"
          aria-label="Label"
          @update:model-value="v => update(`${which}_label`, v)"
        />
      </div>
      <div>
        <div class="insp-label">URL</div>
        <VTextField
          :model-value="p[`${which}_url`] ?? ''"
          placeholder="https://"
          aria-label="URL"
          @update:model-value="v => update(`${which}_url`, v)"
        />
        <AddressWarning :value="p[`${which}_url`]" kind="link" />
      </div>
    </div>
    <SwitchRow
      label="Open in new tab"
      :on="p[`${which}_newTab`] ?? false"
      @change="v => update(`${which}_newTab`, v)"
    />

    <div class="insp-part space-y-3">
      <div class="insp-group">Typography</div>
      <div>
        <div class="insp-label">Font family</div>
        <FontField
          :model-value="style('fontFamily')"
          placeholder="Inherit"
          @update:model-value="v => setStyle('fontFamily', v)"
        />
      </div>
      <div class="grid grid-cols-2 gap-3">
        <div>
          <div class="insp-label">Weight</div>
          <VSelect
            :model-value="style('fontWeight')"
            :items="WEIGHT_OPTIONS"
            item-title="label"
            item-value="value"
            placeholder="Inherit"
            aria-label="Font weight"
            @update:model-value="v => setStyle('fontWeight', v)"
          />
        </div>
        <div>
          <div class="insp-label">Size</div>
          <VTextField
            :model-value="style('fontSize')"
            placeholder="0.875rem"
            aria-label="Font size"
            @update:model-value="v => setStyle('fontSize', v)"
          />
        </div>
        <div v-for="f in TEXT_FIELDS" :key="f.key">
          <div class="insp-label">{{ f.label }}</div>
          <VTextField
            :model-value="style(f.key)"
            :placeholder="f.placeholder"
            :aria-label="f.label"
            @update:model-value="v => setStyle(f.key, v)"
          />
        </div>
      </div>
    </div>

    <div class="insp-part space-y-3">
      <div class="insp-group">Color</div>
      <div>
        <div class="insp-label">Text color</div>
        <ColorAlphaPicker
          :model-value="style('color')"
          label="Text color"
          placeholder="#fff"
          @update:model-value="v => setStyle('color', v)"
        />
      </div>
      <div>
        <div class="mb-1 flex items-center justify-between">
          <div class="insp-label !mb-0">Background</div>
          <button
            type="button"
            class="insp-action"
            @click="setStyle('backgroundColor', 'transparent')"
          >
            Set transparent
          </button>
        </div>
        <ColorAlphaPicker
          :model-value="style('backgroundColor')"
          label="Background"
          :placeholder="which === 'cta' ? 'brand' : 'transparent'"
          @update:model-value="v => setStyle('backgroundColor', v)"
        />
      </div>
    </div>

    <div class="insp-part space-y-2" role="group" aria-label="Alignment">
      <div class="insp-group">Alignment</div>
      <div class="grid grid-cols-3 gap-1">
        <button
          v-for="a in ALIGN"
          :key="a"
          type="button"
          class="insp-cell h-8"
          :aria-pressed="(style('textAlign') || 'center') === a"
          :title="a"
          @click="setStyle('textAlign', a)"
        >
          <AppIcon :icon="`format_align_${a}`" size="18" />
        </button>
      </div>
    </div>

    <div class="insp-part space-y-2">
      <div class="insp-group">Size</div>
      <div class="grid grid-cols-2 gap-3">
        <div v-for="f in SIZE_FIELDS" :key="f.key">
          <div class="insp-label">{{ f.label }}</div>
          <VTextField
            :model-value="style(f.key)"
            placeholder="auto"
            :aria-label="f.label"
            @update:model-value="v => setStyle(f.key, v)"
          />
        </div>
      </div>
    </div>

    <BorderFields
      class="insp-part"
      :value="part => style(BORDER[part])"
      :set="(part, v) => setStyle(BORDER[part], v)"
      :color-placeholder="which === 'cta' ? '#ffffff' : 'rgba(255,255,255,0.4)'"
      radius-placeholder="0.75rem"
    />
    <SidesFields
      class="insp-part"
      label="Padding"
      placeholder="0.625rem 1.5rem"
      :value="side => style(sideKey('padding', side))"
      :set="(side, v) => setStyle(sideKey('padding', side), v)"
    />
    <SidesFields
      class="insp-part"
      label="Margin"
      :value="side => style(sideKey('margin', side))"
      :set="(side, v) => setStyle(sideKey('margin', side), v)"
    />
  </div>
</template>
