<script setup lang="ts">
import { computed } from 'vue'
import { safeLink } from '@/utils/safeUrl'
import type { AnyBlock } from '@/types/tutorial'
import { useThemeColour } from '@/composables/useThemeColour'
import { textOn } from '@/utils/cssColour'

const props = defineProps<{ block: AnyBlock }>()

const p = computed(() => props.block.props as Record<string, any>)
const colour = useThemeColour()

/** On a filled button, light or ink text, whichever reads on its colour (Vuetify's own pick gives 4:1 on red). */
const textStyle = computed(() => {
  const variant = p.value.variant || 'elevated'
  if (variant !== 'elevated' && variant !== 'flat') return undefined
  return { color: textOn(colour(p.value.color), 'var(--b-surface)') }
})

/** The corners an author chose; without a choice, the theme's (plugins/vuetifyTheme.ts). */
const CORNERS: Record<string, string> = {
  '0': '0px',
  xs: '2px',
  sm: '4px',
  md: '6px',
  lg: '8px',
  xl: '12px',
  pill: '9999px',
}
const corners = computed(() => CORNERS[String(p.value.rounded)] ?? undefined)

const wrapperClass = computed(() => {
  if (p.value.block) return 'w-full'
  const a = p.value.alignment ?? 'left'
  if (a === 'center') return 'flex justify-center'
  if (a === 'right') return 'flex justify-end'
  return 'flex justify-start'
})
</script>

<template>
  <div :class="wrapperClass">
    <VBtn
      :variant="p.variant || 'elevated'"
      :color="colour(p.color)"
      :style="textStyle"
      :size="p.size || 'default'"
      :rounded="corners"
      :elevation="p.elevation ?? undefined"
      :block="p.block || false"
      :href="p.action_type === 'url' ? safeLink(p.url) : undefined"
      :target="p.action_type === 'url' && p.new_tab ? '_blank' : undefined"
    >
      <template v-if="p.icon_start" #prepend>
        <AppIcon :icon="p.icon_start" class="text-[18px]" />
      </template>

      {{ p.label || 'Button' }}

      <template v-if="p.icon_end" #append>
        <AppIcon :icon="p.icon_end" class="text-[18px]" />
      </template>
    </VBtn>
  </div>
</template>
