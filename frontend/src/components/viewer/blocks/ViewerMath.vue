<script setup lang="ts">
import { ref, onMounted, watch, computed } from 'vue'
import katex from 'katex'
import 'katex/dist/katex.min.css'

const props = defineProps<{
  latex: string
  displayMode?: boolean
  caption?: string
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

const container = ref<HTMLElement | null>(null)
const errMsg    = ref('')

function render() {
  if (!container.value) return
  errMsg.value = ''
  try {
    katex.render(props.latex || '', container.value, {
      throwOnError: false,
      displayMode: props.displayMode !== false,
    })
  } catch (e: any) {
    errMsg.value = e?.message ?? 'Render error'
  }
}

onMounted(render)
watch(() => [props.latex, props.displayMode], render)

// ── Wrapper styles ─────────────────────────────────────────────────────────────

const outerStyle = computed(() => {
  const s: Record<string, string> = {}
  if (props.wrapperMarginTop)    s.marginTop    = props.wrapperMarginTop
  if (props.wrapperMarginRight)  s.marginRight  = props.wrapperMarginRight
  if (props.wrapperMarginBottom) s.marginBottom = props.wrapperMarginBottom
  if (props.wrapperMarginLeft)   s.marginLeft   = props.wrapperMarginLeft
  if (props.wrapperMargin && !Object.keys(s).length) s.margin = props.wrapperMargin
  return s
})

const shellStyle = computed(() => {
  const s: Record<string, string> = {
    padding: '1.25rem 1rem',
    textAlign: 'center',
  }
  if (props.bgOverride) s.backgroundColor = props.bgOverride
  if (props.borderWidth) {
    s.borderWidth = props.borderWidth
    s.borderStyle = props.borderStyle || 'solid'
    if (props.borderColor) s.borderColor = props.borderColor
  }
  if (props.borderRadius) s.borderRadius = props.borderRadius
  if (props.wrapperPaddingTop)    s.paddingTop    = props.wrapperPaddingTop
  if (props.wrapperPaddingRight)  s.paddingRight  = props.wrapperPaddingRight
  if (props.wrapperPaddingBottom) s.paddingBottom = props.wrapperPaddingBottom
  if (props.wrapperPaddingLeft)   s.paddingLeft   = props.wrapperPaddingLeft
  if (props.wrapperPadding && !s.paddingTop) s.padding = props.wrapperPadding
  return s
})
</script>

<template>
  <div :style="outerStyle">
    <div :style="shellStyle">

      <!-- Empty state -->
      <div v-if="!latex?.trim()" class="text-gray-400 py-4">
        <AppIcon icon="functions" class="text-3xl block mb-1 text-gray-300" />
        <span class="text-xs">No equation source</span>
      </div>

      <template v-else>
        <!-- KaTeX render target -->
        <div ref="container" class="overflow-x-auto" />

        <!-- Error fallback -->
        <p v-if="errMsg" class="mt-2 text-xs text-red-400">
          <code class="font-mono bg-gray-100 px-2 py-0.5 rounded">{{ latex }}</code>
        </p>
      </template>

      <!-- Caption -->
      <p v-if="caption" class="text-xs text-gray-500 italic mt-3 px-1">{{ caption }}</p>

    </div>
  </div>
</template>
