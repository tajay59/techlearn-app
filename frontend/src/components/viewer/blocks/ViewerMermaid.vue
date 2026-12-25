<script setup lang="ts">
import { ref, onMounted, watch, computed } from 'vue'
import { cleanDiagramSvg } from '@/utils/diagramSvg'

const props = defineProps<{
  source: string
  blockId: string
  caption?: string
  theme?: 'neutral' | 'default' | 'dark' | 'forest' | 'base'
  bgOverride?: string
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
  borderWidth?: string
  borderStyle?: string
  borderColor?: string
  borderRadius?: string
}>()

const svgHtml = ref('')
const errMsg = ref('')

// Only the last render shows: an earlier one may finish after it.
let turn = 0

async function render() {
  const mine = ++turn
  errMsg.value = ''
  svgHtml.value = ''
  if (!props.source?.trim()) return
  try {
    // Downloaded on first use, so pages without a diagram don't pay for it.
    const { default: mermaid } = await import('mermaid')
    if (mine !== turn) return
    mermaid.initialize({
      startOnLoad: false,
      theme: props.theme || 'neutral',
      // Authors write the source: no click handlers (Security model TH-14,
      // SC-3). Labels are always SVG text: mermaid 13 has no HTML labels, so
      // the htmlLabels option is gone. No <img> in labels either.
      securityLevel: 'strict',
      imageLabels: false,
      // The source can't change these in a directive or front matter. The keys
      // apply at any depth.
      secure: [
        'secure',
        'securityLevel',
        'startOnLoad',
        'maxTextSize',
        'suppressErrorRendering',
        'maxEdges',
        'themeCSS',
        'imageLabels',
      ],
      suppressErrorRendering: true,
    })
    const id = `mermaid-${props.blockId.replace(/[^a-z0-9]/gi, '')}-${mine}`
    const { svg } = await mermaid.render(id, props.source)
    if (mine !== turn) return
    // Links checked, images and HTML removed (diagramSvg.ts).
    const clean = cleanDiagramSvg(svg)
    if (clean) svgHtml.value = clean
    else errMsg.value = "This diagram can't be shown safely in this browser."
  } catch (e: any) {
    if (mine === turn) errMsg.value = e?.message ?? 'Diagram error'
  }
}

onMounted(render)
watch(() => [props.source, props.theme], render)

// ── Wrapper styles ─────────────────────────────────────────────────────────────

const outerStyle = computed(() => {
  const s: Record<string, string> = {}
  if (props.wrapperMarginTop) s.marginTop = props.wrapperMarginTop
  if (props.wrapperMarginRight) s.marginRight = props.wrapperMarginRight
  if (props.wrapperMarginBottom) s.marginBottom = props.wrapperMarginBottom
  if (props.wrapperMarginLeft) s.marginLeft = props.wrapperMarginLeft
  if (props.wrapperMargin && !Object.keys(s).length) s.margin = props.wrapperMargin
  return s
})

const shellStyle = computed(() => {
  const s: Record<string, string> = {
    padding: '1rem',
    borderRadius: 'var(--brand-radius)',
    border: '1px solid var(--b-border)',
    background: 'var(--b-card)',
  }
  if (props.bgOverride) s.background = props.bgOverride
  if (props.borderWidth) {
    s.borderWidth = props.borderWidth
    s.borderStyle = props.borderStyle || 'solid'
    if (props.borderColor) s.borderColor = props.borderColor
  }
  if (props.borderRadius) s.borderRadius = props.borderRadius
  if (props.wrapperPaddingTop) s.paddingTop = props.wrapperPaddingTop
  if (props.wrapperPaddingRight) s.paddingRight = props.wrapperPaddingRight
  if (props.wrapperPaddingBottom) s.paddingBottom = props.wrapperPaddingBottom
  if (props.wrapperPaddingLeft) s.paddingLeft = props.wrapperPaddingLeft
  if (props.wrapperPadding && !s.paddingTop) s.padding = props.wrapperPadding
  return s
})
</script>

<template>
  <div :style="outerStyle">
    <div :style="shellStyle">
      <!-- Empty state -->
      <div v-if="!source?.trim()" class="text-center py-8 text-b-muted">
        <AppIcon icon="schema" class="text-4xl block mb-2 text-b-faint" />
        <span class="text-xs">No diagram source</span>
      </div>

      <template v-else>
        <!-- Rendered SVG -->
        <div v-if="svgHtml" class="text-center" v-html="svgHtml" />

        <!-- Error -->
        <div v-else-if="errMsg" class="text-center text-b-muted">
          <AppIcon icon="schema" class="text-xl text-b-faint block mb-1" />
          <p class="text-xs text-st-danger mb-2">{{ errMsg }}</p>
          <pre class="text-xs text-b-muted text-left overflow-x-auto">{{ source }}</pre>
        </div>

        <!-- Loading / pending -->
        <div v-else class="text-center text-b-muted">
          <AppIcon icon="schema" class="text-2xl text-b-faint block mb-2" />
          <pre class="text-xs text-b-muted text-left overflow-x-auto">{{ source }}</pre>
        </div>
      </template>

      <!-- Caption -->
      <p v-if="caption" class="mt-3 text-center text-[13px] text-b-muted">{{ caption }}</p>
    </div>
  </div>
</template>

<style scoped>
:deep(svg) {
  display: block;
  margin-inline: auto;
  max-width: 100%;
  height: auto;
}
</style>
