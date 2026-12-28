<script setup lang="ts">
import { computed } from 'vue'
import { safeFile, safeLink } from '@/utils/safeUrl'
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

const action = computed(() => p.value.action_type ?? 'url')
const href = computed(() => {
  if (action.value === 'url') return safeLink(p.value.url)
  if (action.value === 'download') return safeFile(p.value.url)
  return undefined
})

/** To another block of the page; the keyboard goes on from there. */
function onClick() {
  if (action.value !== 'scroll' || !p.value.url) return
  const target = [...document.querySelectorAll<HTMLElement>('[data-block-id]')].find(
    el => el.dataset.blockId === p.value.url,
  )
  if (!target) return
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  target.scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'start' })
  target.tabIndex = -1
  target.focus({ preventScroll: true })
}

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
      :href="href"
      :target="action === 'url' && p.new_tab ? '_blank' : undefined"
      :download="action === 'download' && href ? '' : undefined"
      @click="onClick"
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
