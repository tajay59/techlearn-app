<script setup lang="ts">
import { computed } from 'vue'
import { safeLink } from '@/utils/safeUrl'

const props = defineProps<{
  assetId?: string
  src?: string
  alt?: string
  fit?: string
  caption?: string
  href?: string
  width?: string
  height?: string
  alignment?: string
  imageBorderRadius?: string
  opacity?: number
  imageObjectPosition?: string
  credits?: string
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

// Only https: and this site's own addresses (Security model TH-61).
const linkHref = computed(() => safeLink(props.href))

const resolvedSrc = computed(() => {
  if (props.assetId) return `/media/${props.assetId}`
  if (props.src) return props.src
  return null
})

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
  const s: Record<string, string> = {}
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

const figureStyle = computed(() => {
  // maxWidth: an author's fixed width (e.g. 900px) must never push the page
  // wider than a phone screen (WCAG 1.4.10 Reflow).
  const s: Record<string, string> = { display: 'block', maxWidth: '100%' }
  s.width = props.width || '100%'
  const align = props.alignment || 'left'
  if (align === 'center') {
    s.marginLeft = 'auto'
    s.marginRight = 'auto'
  } else if (align === 'right') {
    s.marginLeft = 'auto'
  }
  return s
})

const imgStyle = computed(() => {
  const s: Record<string, string> = { width: '100%', display: 'block' }
  s.height = props.height || 'auto'
  s.objectFit = props.fit || 'contain'
  if (props.imageBorderRadius) s.borderRadius = props.imageBorderRadius
  if (props.imageObjectPosition) s.objectPosition = props.imageObjectPosition
  if (props.opacity != null) s.opacity = String(props.opacity / 100)
  return s
})
</script>

<template>
  <div :style="outerStyle">
    <div :style="shellStyle">
      <figure :style="figureStyle">
        <!-- Image (optionally wrapped in link) -->
        <template v-if="resolvedSrc">
          <a
            v-if="linkHref"
            :href="linkHref"
            target="_blank"
            rel="noopener noreferrer"
            style="display: block"
          >
            <img
              :src="resolvedSrc"
              :alt="alt || ''"
              :style="imgStyle"
              loading="lazy"
              decoding="async"
            />
            <span class="sr-only">(opens in a new tab)</span>
          </a>
          <img
            v-else
            :src="resolvedSrc"
            :alt="alt || ''"
            :style="imgStyle"
            loading="lazy"
            decoding="async"
          />
        </template>

        <!-- Empty state -->
        <div
          v-else
          class="flex flex-col items-center justify-center gap-2 bg-gray-100 rounded-xl"
          :style="{ height: props.height || '160px' }"
        >
          <AppIcon icon="image" class="text-4xl text-gray-300" />
          <span class="text-xs text-gray-600">{{ alt || 'No image selected' }}</span>
        </div>

        <figcaption v-if="caption" class="text-center text-sm text-gray-600 mt-2 px-2">
          {{ caption }}
        </figcaption>

        <p v-if="credits" class="text-[11px] text-gray-600 italic mt-1 px-2 text-right">
          {{ credits }}
        </p>
      </figure>
    </div>
  </div>
</template>
