<script setup lang="ts">
import { calmMotion } from '@/utils/calmMotion'
import { ref, computed } from 'vue'

interface CarouselSlide {
  id: string
  assetId?: string
  src?: string
  alt?: string
  caption?: string
  overlayEnabled?: boolean
  authorName?: string
  authorSubtitle?: string
  avatarAssetId?: string
}

// Vue turns an absent switch into "off"; these two are on unless turned off.
const props = withDefaults(
  defineProps<{
    slides?: CarouselSlide[]
    direction?: 'horizontal' | 'vertical'
    carouselHeight?: string
    showArrows?: boolean
    showDelimiters?: boolean
    progressBar?: boolean
    progressColor?: string
    cycle?: boolean
    interval?: number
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
  }>(),
  { showArrows: true, showDelimiters: true },
)

const currentIndex = ref(0)

const resolvedSlides = computed(() => props.slides ?? [])

function slideImageSrc(slide: CarouselSlide): string | null {
  if (slide.assetId) return `/media/${slide.assetId}`
  if (slide.src) return slide.src
  return null
}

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
</script>

<template>
  <div :style="outerStyle">
    <div :style="shellStyle">
      <!-- Empty state -->
      <div
        v-if="resolvedSlides.length === 0"
        class="flex flex-col items-center justify-center gap-2 bg-b-surface2 rounded-brand"
        :style="{ height: carouselHeight || '400px' }"
      >
        <AppIcon icon="slideshow" class="text-5xl text-b-faint" />
        <span class="text-xs text-b-muted">No slides added</span>
      </div>

      <VCarousel
        v-else
        v-model="currentIndex"
        :direction="direction ?? 'horizontal'"
        :height="carouselHeight ?? '400px'"
        :show-arrows="showArrows"
        :hide-delimiters="!showDelimiters"
        hide-delimiter-background
        :class="{ 'with-dots': showDelimiters }"
        :cycle="!!cycle && !calmMotion()"
        :interval="interval ?? 3000"
        :progress="progressBar ? progressColor || 'var(--brand-primary)' : false"
      >
        <VCarouselItem v-for="(slide, i) in resolvedSlides" :key="slide.id">
          <!-- Background image -->
          <VImg
            v-if="slideImageSrc(slide)"
            :src="slideImageSrc(slide)!"
            :alt="slide.alt"
            height="100%"
            cover
          />
          <div v-else class="w-full h-full flex items-center justify-center bg-b-surface2">
            <AppIcon icon="image" class="text-5xl text-b-muted" />
          </div>

          <!-- Slide counter: its own dark ground, as any picture may be behind it -->
          <div
            class="absolute top-3 right-3 z-10 rounded-chip bg-black/70 px-2 py-0.5 font-mono text-[12px] tabular-nums text-white"
          >
            {{ i + 1 }} / {{ resolvedSlides.length }}
          </div>

          <!-- Author overlay -->
          <div
            v-if="slide.overlayEnabled"
            class="absolute bottom-0 left-0 p-4 z-10"
            style="pointer-events: none"
          >
            <VScrollXTransition>
              <VCard
                v-show="currentIndex === i"
                variant="tonal"
                color="white"
                style="pointer-events: auto; max-width: 280px; backdrop-filter: blur(8px)"
              >
                <VCardText class="d-flex align-center gap-3 pa-3">
                  <VAvatar
                    v-if="slide.avatarAssetId"
                    :image="`/media/${slide.avatarAssetId}`"
                    size="40"
                  />
                  <VAvatar v-else color="var(--b-ink-2)" size="40">
                    <AppIcon icon="person" size="20" class="text-white" />
                  </VAvatar>
                  <div>
                    <div class="text-sm font-semibold text-white leading-tight">
                      {{ slide.authorName }}
                    </div>
                    <div
                      v-if="slide.authorSubtitle"
                      class="text-[12px] leading-tight text-white/80"
                    >
                      {{ slide.authorSubtitle }}
                    </div>
                  </div>
                </VCardText>
              </VCard>
            </VScrollXTransition>
          </div>

          <!-- Caption -->
          <div
            v-if="slide.caption"
            class="absolute inset-x-0 bottom-0 bg-black/70 px-4 py-2 text-center text-[13px] text-white"
          >
            {{ slide.caption }}
          </div>
        </VCarouselItem>
      </VCarousel>
    </div>
  </div>
</template>

<style scoped>
/* The dots have a row of their own under the picture, so that they never lie
   over a caption. The height the author chose is that of both together. */
.with-dots :deep(.v-window__container) {
  height: calc(100% - 40px);
}
.with-dots :deep(.v-window-item) {
  height: 100%;
}
.with-dots :deep(.v-carousel__controls) {
  height: 40px;
  color: var(--b-subtle);
}
.with-dots :deep(.v-carousel__controls__item .v-icon) {
  opacity: 1;
}
.with-dots :deep(.v-carousel__controls__item.v-btn--active .v-icon) {
  color: var(--brand-primary);
}
</style>
