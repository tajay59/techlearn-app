<script setup lang="ts">
import { computed } from 'vue'
import { renderMarkdown } from '@/utils/markdown'
import type { TextComponentConfig } from '@/types/blocks/textConfig'
import { resolveResponsive } from '@/types/blocks/textConfig'

const props = defineProps<{
  text?: string
  alignment?: string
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

// Sanitised, and escaped if sanitising isn't possible (Security model TH-13).
const html = computed(() => renderMarkdown(props.textConfig?.content?.text ?? props.text ?? ''))

function buildTextStyle(config: TextComponentConfig | undefined): Record<string, string> {
  if (!config) return {}
  const out: Record<string, string | undefined> = {}
  const { typography: t, layout: l, appearance: a } = config
  if (t) {
    if (t.fontFamily) out.fontFamily = t.fontFamily
    if (t.fontWeight) out.fontWeight = t.fontWeight
    if (t.color) out.color = t.color
    if (t.fontStyle) out.fontStyle = t.fontStyle
    if (t.textDecoration) out.textDecoration = t.textDecoration
    const fontSize = resolveResponsive(t.fontSize, 'desktop')
    const lineHeight = resolveResponsive(t.lineHeight, 'desktop')
    const letterSpacing = resolveResponsive(t.letterSpacing, 'desktop')
    const alignment = resolveResponsive(t.alignment, 'desktop')
    if (fontSize) out.fontSize = fontSize
    if (lineHeight) out.lineHeight = lineHeight
    if (letterSpacing) out.letterSpacing = letterSpacing
    if (alignment) out.textAlign = alignment
  }
  if (l) {
    const margin = resolveResponsive(l.margin, 'desktop')
    const padding = resolveResponsive(l.padding, 'desktop')
    const width = resolveResponsive(l.width, 'desktop')
    if (margin) out.margin = margin
    if (padding) out.padding = padding
    // The author's width replaces the reading measure.
    if (width) {
      out.width = width
      out['--prose-measure'] = 'none'
    }
  }
  if (a) {
    if (a.opacity !== undefined) out.opacity = String(a.opacity)
    if (a.blendMode) out.mixBlendMode = a.blendMode
  }
  return Object.fromEntries(Object.entries(out).filter(([, v]) => v !== undefined)) as Record<
    string,
    string
  >
}

const effectiveAlignment = computed(
  () => resolveResponsive(props.textConfig?.typography?.alignment, 'desktop') ?? props.alignment,
)

const proseStyle = computed(() => buildTextStyle(props.textConfig))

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
  <div :style="outerStyle">
    <div :style="innerStyle">
      <div
        class="prose-content"
        :class="{
          'text-center': effectiveAlignment === 'center',
          'text-right': effectiveAlignment === 'right',
        }"
        :style="proseStyle"
        v-html="html"
      />
    </div>
  </div>
</template>

<style scoped>
.prose-content {
  color: var(--b-ink);
  line-height: 1.7;
  /* body-lg; a callout asks for less */
  font-size: var(--prose-size, 1.125rem);
}
@media (max-width: 599.98px) {
  .prose-content {
    font-size: var(--prose-size, 1.0625rem);
  }
}
.prose-content :deep(p) {
  margin: 0 0 1em;
}
.prose-content :deep(p:last-child) {
  margin-bottom: 0;
}
.prose-content :deep(strong) {
  font-weight: 600;
}
.prose-content :deep(em) {
  font-style: italic;
}
.prose-content :deep(a) {
  color: var(--brand-primary);
  text-decoration: underline;
  text-underline-offset: 2px;
}
.prose-content :deep(a:hover) {
  text-decoration-thickness: 2px;
}
.prose-content :deep(code) {
  background: var(--b-surface-2);
  padding: 0.1em 0.35em;
  border-radius: var(--chip-radius);
  font-size: 0.875em;
  font-family: var(--font-mono);
}
.prose-content :deep(ul),
.prose-content :deep(ol) {
  margin: 0.75em 0;
  padding-left: 1.5em;
}
.prose-content :deep(ul) {
  list-style-type: disc;
}
.prose-content :deep(ol) {
  list-style-type: decimal;
}
.prose-content :deep(li) {
  margin: 0.25em 0;
}
.prose-content :deep(blockquote) {
  border-left: 1px solid var(--b-border-2);
  margin: 1em 0;
  padding: 0.25em 1em;
  color: var(--b-muted);
  font-style: italic;
}
.prose-content :deep(h1),
.prose-content :deep(h2),
.prose-content :deep(h3),
.prose-content :deep(h4) {
  font-weight: 600;
  margin: 1.25em 0 0.5em;
}
.prose-content :deep(hr) {
  border: none;
  border-top: 1px solid var(--b-border);
  margin: 1.5em 0;
}
/* A readable measure: about 75 characters a line, however wide the canvas.
   Only text has it; tables and code keep the full width. */
.prose-content :deep(> :is(p, ul, ol, blockquote, h1, h2, h3, h4)) {
  max-width: var(--prose-measure, var(--reading-measure, 36em));
}
.prose-content.text-center :deep(> :is(p, ul, ol, blockquote, h1, h2, h3, h4)) {
  margin-inline: auto;
}
.prose-content.text-right :deep(> :is(p, ul, ol, blockquote, h1, h2, h3, h4)) {
  margin-left: auto;
}
</style>
