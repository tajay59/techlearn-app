<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

const props = defineProps<{
  html?: string
  css?: string
  js?: string
  height?: string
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

const isEmpty = computed(() => !props.html?.trim() && !props.css?.trim() && !props.js?.trim())

const content = computed(
  () =>
    '<!DOCTYPE html>' +
    (props.css ? `<style>${props.css}</style>` : '') +
    (props.html || '') +
    // The escape keeps this .vue file's own <script> block from ending here.
    // eslint-disable-next-line no-useless-escape
    (props.js ? `<script>${props.js}<\/script>` : ''),
)

// The frame is /embed-frame.html, which runs the author's code in a frame of its
// own (/embed-code.html). Their policies (nginx.conf) let the inline script run
// but not request anything from other sites or open one in the frame. It asks for
// the code each time it loads, which includes every time it is moved in the page,
// as when the author reorders blocks.
const frame = ref<HTMLIFrameElement | null>(null)

function onMessage(event: MessageEvent) {
  if (!frame.value || event.source !== frame.value.contentWindow) return
  if (event.data?.type !== 'techlearn:embed-ready') return
  // '*' because the sandboxed frame has no origin to name.
  frame.value.contentWindow?.postMessage({ type: 'techlearn:embed', html: content.value }, '*')
}

onMounted(() => window.addEventListener('message', onMessage))
onBeforeUnmount(() => window.removeEventListener('message', onMessage))

const iframeHeight = computed(() => props.height || '300px')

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
    borderRadius: 'var(--brand-radius)',
    overflow: 'hidden',
    border: '1px solid var(--b-border)',
  }
  if (props.bgOverride) s.backgroundColor = props.bgOverride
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
      <div
        v-if="isEmpty"
        class="flex flex-col items-center justify-center gap-2 py-12 bg-b-surface"
      >
        <AppIcon icon="html" class="text-4xl text-b-faint" />
        <span class="text-xs text-b-muted">No HTML content</span>
      </div>

      <!-- Always sandboxed with scripts only, never allow-same-origin: the
           author's code runs in an opaque origin, away from the reader's
           session (ADR-0010, TAD RISK-7). -->
      <iframe
        v-else
        ref="frame"
        :key="content"
        src="/embed-frame.html"
        title="Embedded content"
        sandbox="allow-scripts"
        class="w-full block"
        style="border: none"
        :style="{ height: iframeHeight }"
      />
    </div>
  </div>
</template>
