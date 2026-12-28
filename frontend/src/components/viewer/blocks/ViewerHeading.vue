<script setup lang="ts">
import { computed } from 'vue'
import { textTag } from '@/utils/safeTag'
import type { TextComponentConfig } from '@/types/blocks/textConfig'
import { usePageView } from '@/composables/usePageView'
import { textStyle } from '@/utils/textStyle'

const props = defineProps<{
  text?: string
  level?: string
  textConfig?: TextComponentConfig
  borderWidth?: string
  borderStyle?: string
  borderColor?: string
  borderRadius?: string
  wrapperPadding?: string
  wrapperPaddingTop?: string
  wrapperPaddingRight?: string
  wrapperPaddingBottom?: string
  wrapperPaddingLeft?: string
  wrapperMargin?: string
  wrapperMarginTop?: string
  wrapperMarginRight?: string
  wrapperMarginBottom?: string
  wrapperMarginLeft?: string
  bgOverride?: string
}>()

const { screen, hides } = usePageView()

const DEFAULT_FONT_SIZE: Record<string, string> = {
  h1: '2.25rem',
  h2: '1.875rem',
  h3: '1.5rem',
  h4: '1.25rem',
  h5: '1.125rem',
  h6: '1rem',
}

// Only text elements, whatever the stored value (Security model TH-64).
const headingTag = computed(() =>
  textTag(props.textConfig?.content?.semanticTag ?? props.level, 'h2'),
)

const headingStyle = computed(() => ({
  fontWeight: '600',
  letterSpacing: '-0.02em',
  lineHeight: '1.2',
  color: 'var(--b-ink)',
  fontSize: DEFAULT_FONT_SIZE[props.level || 'h2'] ?? '1.875rem',
  ...textStyle(props.textConfig, screen.value),
}))

const headingText = computed(() => props.textConfig?.content?.text ?? props.text ?? '')

const outerStyle = computed(() => ({
  margin:
    props.wrapperMargin ||
    props.wrapperMarginTop ||
    props.wrapperMarginRight ||
    props.wrapperMarginBottom ||
    props.wrapperMarginLeft
      ? props.wrapperMargin ||
        `${props.wrapperMarginTop || '0'} ${props.wrapperMarginRight || '0'} ${props.wrapperMarginBottom || '0'} ${props.wrapperMarginLeft || '0'}`
      : undefined,
}))

const innerStyle = computed(() => {
  const padding =
    props.wrapperPadding ||
    props.wrapperPaddingTop ||
    props.wrapperPaddingRight ||
    props.wrapperPaddingBottom ||
    props.wrapperPaddingLeft
      ? props.wrapperPadding ||
        `${props.wrapperPaddingTop || '0'} ${props.wrapperPaddingRight || '0'} ${props.wrapperPaddingBottom || '0'} ${props.wrapperPaddingLeft || '0'}`
      : undefined

  return {
    backgroundColor: props.bgOverride || undefined,
    padding: padding || undefined,
    borderRadius: props.borderRadius || undefined,
    borderWidth: props.borderWidth || undefined,
    borderStyle: props.borderWidth ? (props.borderStyle ?? 'solid') : undefined,
    borderColor: props.borderWidth ? (props.borderColor ?? 'var(--b-ink)') : undefined,
  }
})
</script>

<template>
  <div v-if="!hides(textConfig?.responsive)" :style="outerStyle">
    <div :style="innerStyle">
      <component
        :is="headingTag"
        :style="headingStyle"
        :aria-label="textConfig?.accessibility?.ariaLabel || undefined"
        >{{ headingText }}</component
      >
    </div>
  </div>
</template>
