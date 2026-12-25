<script setup lang="ts">
// The badge above a hero's title.
import ColorAlphaPicker from '@/components/shared/ColorAlphaPicker.vue'
import BorderFields from '../parts/BorderFields.vue'
import SwitchRow from '../parts/SwitchRow.vue'
import type { HeroProps } from '@/types/blocks/hero'

defineProps<{ p: HeroProps; update: (key: keyof HeroProps, value: unknown) => void }>()

const BORDER = {
  width: 'badgeBorderWidth',
  style: 'badgeBorderStyle',
  color: 'badgeBorderColor',
  radius: 'badgeBorderRadius',
} as const
</script>

<template>
  <div class="space-y-4">
    <SwitchRow
      label="Visible"
      :on="p.badgeVisible ?? false"
      @change="v => update('badgeVisible', v)"
    />
    <div>
      <div class="insp-label">Text</div>
      <VTextField
        :model-value="(p.badgeText as string) ?? ''"
        placeholder="Available for Work"
        aria-label="Badge text"
        @update:model-value="v => update('badgeText', v)"
      />
    </div>
    <div>
      <div class="mb-1 flex items-center justify-between">
        <div class="insp-label !mb-0">Background</div>
        <button type="button" class="insp-action" @click="update('badgeColor', 'transparent')">
          Transparent
        </button>
      </div>
      <ColorAlphaPicker
        :model-value="(p.badgeColor as string) ?? ''"
        label="Background"
        placeholder="rgba(255,255,255,0.15)"
        @update:model-value="v => update('badgeColor', v)"
      />
    </div>
    <div>
      <div class="insp-label">Dot color</div>
      <ColorAlphaPicker
        :model-value="(p.badgeDotColor as string) ?? ''"
        label="Dot color"
        placeholder="#22c55e"
        @update:model-value="v => update('badgeDotColor', v)"
      />
    </div>
    <BorderFields
      class="insp-part"
      :value="part => (p[BORDER[part]] as string) ?? ''"
      :set="(part, v) => update(BORDER[part], v)"
      color-placeholder="#ffffff"
      radius-label="Radius"
      radius-placeholder="9999px"
    />
    <div>
      <div class="insp-label">Border gradient</div>
      <VTextField
        :model-value="(p.badgeBorderGradient as string) ?? ''"
        placeholder="linear-gradient(to right, #f00, #00f)"
        aria-label="Border gradient"
        @update:model-value="v => update('badgeBorderGradient', v)"
      />
      <p class="insp-hint">Overrides border color. Requires border width.</p>
    </div>
  </div>
</template>
