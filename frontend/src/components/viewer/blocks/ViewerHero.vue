<template>
  <!-- Outer: handles margin only -->
  <div
    ref="heroEl"
    :style="{
      margin:
        wrapperMargin ||
        wrapperMarginTop ||
        wrapperMarginRight ||
        wrapperMarginBottom ||
        wrapperMarginLeft
          ? wrapperMargin ||
            `${wrapperMarginTop || '0'} ${wrapperMarginRight || '0'} ${wrapperMarginBottom || '0'} ${wrapperMarginLeft || '0'}`
          : undefined,
    }"
  >
    <!-- Inner: border-radius + border shell (no overflow-hidden here to avoid choppy edges) -->
    <div
      class="relative isolate"
      :style="{
        borderRadius: borderRadius ?? '1rem',
        borderWidth: borderWidth || undefined,
        borderStyle: borderWidth ? (borderStyle ?? 'solid') : undefined,
        borderColor: borderWidth ? (borderColor ?? 'var(--b-ink)') : undefined,
      }"
    >
      <!-- Background + overflow clip — padding lives here so background fills edge-to-edge
       while content is inset from the background boundary -->
      <div
        ref="bgEl"
        class="relative overflow-hidden"
        :style="[
          {
            borderRadius: borderRadius ?? '1rem',
            padding:
              wrapperPadding ||
              wrapperPaddingTop ||
              wrapperPaddingRight ||
              wrapperPaddingBottom ||
              wrapperPaddingLeft
                ? wrapperPadding ||
                  `${wrapperPaddingTop || '0'} ${wrapperPaddingRight || '0'} ${wrapperPaddingBottom || '0'} ${wrapperPaddingLeft || '0'}`
                : (contentPadding ?? '4rem 2rem'),
            backgroundSize: bgType === 'gradient' ? '200% 200%' : undefined,
            backgroundPosition: bgType === 'gradient' ? '0% 0%' : undefined,
          },
          bgType === 'gradient' && bgGradient
            ? { background: bgGradient }
            : bgType === 'solid'
              ? { backgroundColor: bgOverride ?? 'var(--hero-bg)' }
              : bgType === 'image' || bgType === 'video'
                ? {}
                : bgOverride
                  ? { backgroundColor: bgOverride }
                  : bgGradient
                    ? { background: bgGradient }
                    : bgImage
                      ? {}
                      : { background: 'var(--hero-bg)' },
        ]"
      >
        <!-- Dedicated image layer — animated independently so GSAP never touches content -->
        <div
          v-if="(bgType === 'image' && bgImage) || (!bgType && bgImage)"
          ref="bgImageEl"
          class="absolute inset-0"
          :style="{
            backgroundImage: `url(${bgImage})`,
            backgroundSize: bgFit ?? 'cover',
            backgroundPosition: 'center',
            backgroundRepeat: 'no-repeat',
          }"
        />

        <!-- Video background layer (desktop) / poster fallback (mobile) -->
        <template v-if="bgType === 'video' && bgVideoAssetId">
          <video
            v-if="!isMobile"
            ref="bgVideoEl"
            class="absolute inset-0 w-full h-full object-cover"
            :autoplay="bgVideoAutoplay !== false"
            :muted.prop="bgVideoMuted !== false"
            :loop="bgVideoLoop !== false"
            playsinline
            :poster="bgVideoPosterAssetId ? `/media/${bgVideoPosterAssetId}` : undefined"
          >
            <source :src="`/media/${bgVideoAssetId}`" type="video/mp4" />
          </video>
          <div
            v-else-if="bgVideoPosterAssetId"
            class="absolute inset-0"
            :style="{
              backgroundImage: `url(/media/${bgVideoPosterAssetId})`,
              backgroundSize: 'cover',
              backgroundPosition: 'center',
              backgroundRepeat: 'no-repeat',
            }"
          />
        </template>

        <!-- Background overlay -->
        <div
          v-if="
            (((bgType === 'image' || (!bgType && bgImage)) && bgImage) || bgType === 'video') &&
            (overlayColor || overlayOpacity)
          "
          class="absolute inset-0"
          :style="{
            backgroundColor: overlayColor ?? 'black',
            opacity: String(overlayOpacity ?? 0.4),
          }"
        />

        <!-- Two-column wrapper when sideImageAssetId is set -->
        <div
          class="relative"
          :class="!sideImageAssetId || isMobile ? 'flex flex-col' : ''"
          :style="
            sideImageAssetId && !isMobile
              ? {
                  display: 'grid',
                  gridTemplateColumns:
                    sideImagePosition === 'left'
                      ? `${sideImageSize ?? '45%'} 1fr`
                      : `1fr ${sideImageSize ?? '45%'}`,
                }
              : {}
          "
        >
          <!-- Content column -->
          <div
            class="flex flex-col text-white"
            :class="alignClass[contentAlignment ?? 'left']"
            :style="{
              minHeight: minHeight || undefined,
              padding: sideImageAssetId ? (contentColPadding ?? '0px') : undefined,
              margin: sideImageAssetId ? (contentColMargin ?? '0px') : undefined,
              gap: contentGap || undefined,
              justifyContent: contentJustifyContent || undefined,
              alignItems: contentAlignItems || undefined,
              flexWrap: (contentFlexWrap as any) || undefined,
              gridColumn:
                sideImageAssetId && !isMobile && sideImagePosition === 'left' ? 2 : undefined,
              gridRow: sideImageAssetId && !isMobile ? 1 : undefined,
            }"
          >
            <!-- Badge -->
            <div
              v-if="badgeVisible && badgeText"
              ref="badgeEl"
              class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium mb-3 self-start"
              :style="badgeStyle"
            >
              <span
                ref="dotEl"
                class="w-2 h-2 rounded-full shrink-0"
                :style="{ backgroundColor: badgeDotColor ?? 'var(--st-success)' }"
              />
              {{ badgeText }}
            </div>

            <component
              :is="titleTag"
              v-if="!titleHidden"
              ref="titleEl"
              class="display mb-3 text-4xl font-semibold leading-[1.1] text-balance"
              :style="[elStyle(titleStyle), titleCssStyle]"
              :aria-label="titleConfig?.accessibility?.ariaLabel || undefined"
              :role="titleConfig?.accessibility?.role || undefined"
              >{{ titleText }}</component
            >

            <component
              :is="subtitleTag"
              v-if="!subtitleHidden"
              ref="subtitleEl"
              class="mb-6 max-w-(--reading-measure) text-lg opacity-85"
              :style="[elStyle(subtitleStyle), subtitleCssStyle]"
              :aria-label="subtitleConfig?.accessibility?.ariaLabel || undefined"
              :role="subtitleConfig?.accessibility?.role || undefined"
              >{{ subtitleText }}</component
            >

            <div
              ref="ctaRowEl"
              class="flex gap-3"
              :class="[
                ctaDirection === 'vertical' ? 'flex-col' : 'flex-row flex-wrap',
                contentAlignment === 'right'
                  ? 'items-end'
                  : contentAlignment === 'center'
                    ? 'items-center'
                    : 'items-start',
                ctaDirection !== 'vertical' &&
                  (contentAlignment === 'right'
                    ? 'justify-end'
                    : contentAlignment === 'center'
                      ? 'justify-center'
                      : 'justify-start'),
              ]"
            >
              <a
                v-if="ctaVisible !== false && cta_label"
                ref="cta1El"
                :href="safeLink(cta_url) ?? '#'"
                :target="cta_newTab ? '_blank' : undefined"
                :rel="cta_newTab ? 'noopener noreferrer' : undefined"
                class="block w-fit px-6 py-2.5 rounded-brand font-medium text-sm text-center"
                :style="{
                  backgroundColor: 'var(--brand-primary)',
                  color: 'var(--brand-on)',
                  ...elStyle(ctaStyle),
                }"
                @mousemove="onCtaMove($event, cta1El)"
                @mouseleave="onCtaLeave(cta1El)"
                >{{ cta_label }}</a
              >

              <a
                v-if="cta2Visible"
                ref="cta2El"
                :href="safeLink(cta2_url) ?? '#'"
                :target="cta2_newTab ? '_blank' : undefined"
                :rel="cta2_newTab ? 'noopener noreferrer' : undefined"
                class="block w-fit px-6 py-2.5 rounded-brand font-medium text-sm border border-white/40 text-center"
                :style="{ backgroundColor: 'transparent', color: 'white', ...elStyle(cta2Style) }"
                @mousemove="onCtaMove($event, cta2El)"
                @mouseleave="onCtaLeave(cta2El)"
                >{{ cta2_label }}</a
              >
            </div>
          </div>

          <!-- Side image — uses background-image so transparent PNGs composite
           correctly against the hero's gradient/solid background -->
          <div
            v-if="sideImageAssetId"
            :style="{
              margin: sideImageMargin ?? '0px',
              padding: sideImagePadding ?? '0px',
              height: isMobile ? '220px' : undefined,
              order: isMobile && sideImagePosition === 'left' ? -1 : undefined,
              gridColumn: !isMobile ? (sideImagePosition === 'left' ? 1 : 2) : undefined,
              gridRow: !isMobile ? 1 : undefined,
              backgroundImage: `url(/media/${sideImageAssetId})`,
              backgroundSize: sideImageScale ?? 'cover',
              backgroundPosition: sideImageObjectPosition ?? 'center',
              backgroundRepeat: 'no-repeat',
            }"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { textTag } from '@/utils/safeTag'
import { safeLink } from '@/utils/safeUrl'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import type { HeroProps } from '@/types/blocks/hero'
import type { ElementStyle } from '@/types/tutorial'
import { resolveResponsive, DEFAULT_BREAKPOINTS } from '@/types/blocks/textConfig'
import type {
  TextComponentConfig,
  Breakpoint,
  EntranceAnimation,
  AnimationEasing,
} from '@/types/blocks/textConfig'

gsap.registerPlugin(ScrollTrigger)

const props = defineProps<HeroProps & { bgOverride?: string }>()

// ── Template refs ──────────────────────────────────────────────────────────
const heroEl = ref<HTMLElement | null>(null)
const bgEl = ref<HTMLElement | null>(null)
const bgImageEl = ref<HTMLElement | null>(null)
const bgVideoEl = ref<HTMLVideoElement | null>(null)
const badgeEl = ref<HTMLElement | null>(null)
const dotEl = ref<HTMLElement | null>(null)
const titleEl = ref<HTMLElement | null>(null)
const subtitleEl = ref<HTMLElement | null>(null)
const ctaRowEl = ref<HTMLElement | null>(null)
const cta1El = ref<HTMLElement | null>(null)
const cta2El = ref<HTMLElement | null>(null)

// ── Responsive: tracks the hero element's own width, so the builder's
//    Mobile toggle (which narrows the canvas container) works correctly ─────
const isMobile = ref(false)
const isTablet = ref(false)
let _ro: ResizeObserver | null = null

const currentBreakpoint = computed<Breakpoint>(() =>
  isMobile.value ? 'mobile' : isTablet.value ? 'tablet' : 'desktop',
)

function _onResize(entries: ResizeObserverEntry[]) {
  const w = entries[0].contentRect.width
  const bp = props.breakpoints
  isMobile.value = w <= (bp?.mobile ?? DEFAULT_BREAKPOINTS.mobile)
  isTablet.value = w <= (bp?.tablet ?? DEFAULT_BREAKPOINTS.tablet)
}

// ── Cleanup tracking ───────────────────────────────────────────────────────
const triggers: ScrollTrigger[] = []
const tweens: gsap.core.Tween[] = []
const hoverCleanups: Array<() => void> = []

function killAll() {
  triggers.forEach(t => t.kill())
  triggers.length = 0
  tweens.forEach(t => t.kill())
  tweens.length = 0
  hoverCleanups.forEach(fn => fn())
  hoverCleanups.length = 0
}

// ── 1. Staggered entrance + custom per-element animations ─────────────────

function gsapEasing(easing: AnimationEasing): string {
  const MAP: Record<AnimationEasing, string> = {
    ease: 'power2.inOut',
    'ease-in': 'power2.in',
    'ease-out': 'power2.out',
    'ease-in-out': 'power2.inOut',
    linear: 'linear',
    spring: 'elastic.out(1, 0.5)',
    bounce: 'bounce.out',
  }
  return MAP[easing] ?? 'power2.out'
}

function runEntranceAnim(el: HTMLElement, anim: EntranceAnimation, baseDelay = 0) {
  const type = anim.type ?? 'none'
  if (type === 'none') return

  const dur = anim.duration ?? 0.6
  const ease = gsapEasing(anim.easing ?? 'ease-out')
  const delay = (anim.delay ?? 0) + baseDelay

  const fromVars: gsap.TweenVars = { opacity: 0 }
  if (type === 'slide') {
    const dir = anim.direction ?? 'up'
    if (dir === 'up') fromVars.y = 40
    else if (dir === 'down') fromVars.y = -40
    else if (dir === 'left') fromVars.x = 40
    else if (dir === 'right') fromVars.x = -40
  } else if (type === 'zoom') {
    fromVars.scale = (anim.direction ?? 'up') === 'down' ? 1.2 : 0.8
  } else if (type === 'blur') {
    fromVars.filter = 'blur(8px)'
  } else if (type === 'rotate') {
    fromVars.rotation = -15
    fromVars.y = 20
  }

  const toVars: gsap.TweenVars = {
    opacity: 1,
    y: 0,
    x: 0,
    scale: 1,
    filter: 'none',
    rotation: 0,
    duration: dur,
    ease,
    delay,
  }

  const run = () => {
    gsap.set(el, fromVars)
    tweens.push(gsap.to(el, toVars))
  }

  if (anim.trigger === 'onScroll' && heroEl.value) {
    triggers.push(
      ScrollTrigger.create({ trigger: heroEl.value, start: 'top 95%', once: true, onEnter: run }),
    )
  } else {
    const rect = heroEl.value?.getBoundingClientRect()
    const visible = !rect || rect.top < window.innerHeight * 0.95
    if (visible) {
      run()
    } else {
      triggers.push(
        ScrollTrigger.create({
          trigger: heroEl.value!,
          start: 'top 95%',
          once: true,
          onEnter: run,
        }),
      )
    }
  }
}

function initEntrance() {
  if (!heroEl.value) return

  const titleEntrance = props.titleConfig?.interaction?.entrance
  const subEntrance = props.subtitleConfig?.interaction?.entrance
  const hasCustomTitle = !!titleEntrance?.type && titleEntrance.type !== 'none'
  const hasCustomSub = !!subEntrance?.type && subEntrance.type !== 'none'

  const staggerItems = [
    badgeEl.value,
    !hasCustomTitle ? titleEl.value : null,
    !hasCustomSub ? subtitleEl.value : null,
    ctaRowEl.value,
  ].filter(Boolean) as HTMLElement[]

  if (staggerItems.length) {
    const rect = heroEl.value.getBoundingClientRect()
    const alreadyVisible = rect.top < window.innerHeight * 0.95

    if (alreadyVisible) {
      gsap.set(staggerItems, { opacity: 0, y: 20 })
      gsap.to(staggerItems, {
        opacity: 1,
        y: 0,
        duration: 0.7,
        ease: 'power3.out',
        stagger: 0.13,
        delay: 0.15,
      })
    } else {
      gsap.set(staggerItems, { opacity: 0, y: 20 })
      const tl = gsap.timeline({
        scrollTrigger: { trigger: heroEl.value, start: 'top 95%', once: true },
      })
      tl.to(staggerItems, { opacity: 1, y: 0, duration: 0.7, ease: 'power3.out', stagger: 0.13 })
      if (tl.scrollTrigger) triggers.push(tl.scrollTrigger)
    }
  }

  if (hasCustomTitle && titleEl.value) runEntranceAnim(titleEl.value, titleEntrance!, 0)
  if (hasCustomSub && subtitleEl.value) runEntranceAnim(subtitleEl.value, subEntrance!, 0.1)
}

// ── 2. Hover effects ───────────────────────────────────────────────────────
function initHoverEffect(
  el: HTMLElement | null,
  hover: { type?: string; duration?: number } | undefined,
) {
  if (!el || !hover?.type || hover.type === 'none') return
  const type = hover.type
  const dur = hover.duration ?? 0.2

  const enter = () => {
    if (type === 'lift') gsap.to(el, { y: -6, duration: dur, ease: 'power2.out' })
    else if (type === 'scale') gsap.to(el, { scale: 1.04, duration: dur, ease: 'power2.out' })
    else if (type === 'glow')
      gsap.to(el, { filter: 'brightness(1.2)', duration: dur, ease: 'power2.out' })
    else if (type === 'underline') el.style.textDecoration = 'underline'
  }
  const leave = () => {
    if (type === 'lift') gsap.to(el, { y: 0, duration: dur * 2, ease: 'elastic.out(1, 0.4)' })
    else if (type === 'scale')
      gsap.to(el, { scale: 1, duration: dur * 2, ease: 'elastic.out(1, 0.4)' })
    else if (type === 'glow') gsap.to(el, { filter: 'none', duration: dur, ease: 'power2.out' })
    else if (type === 'underline') el.style.textDecoration = ''
  }

  el.addEventListener('mouseenter', enter)
  el.addEventListener('mouseleave', leave)
  hoverCleanups.push(() => {
    el.removeEventListener('mouseenter', enter)
    el.removeEventListener('mouseleave', leave)
  })
}

// ── 2. Badge dot pulse ─────────────────────────────────────────────────────
function initDotPulse() {
  if (!dotEl.value) return
  const tween = gsap.to(dotEl.value, {
    scale: 1.5,
    opacity: 0.5,
    repeat: -1,
    yoyo: true,
    duration: 0.85,
    ease: 'sine.inOut',
  })
  tweens.push(tween)
}

// ── 3. CTA magnetic hover ──────────────────────────────────────────────────
function onCtaMove(e: MouseEvent, el: HTMLElement | null) {
  if (!el) return
  const { left, top, width, height } = el.getBoundingClientRect()
  gsap.to(el, {
    x: (e.clientX - left - width / 2) * 0.28,
    y: (e.clientY - top - height / 2) * 0.28,
    duration: 0.25,
    ease: 'power2.out',
  })
}
function onCtaLeave(el: HTMLElement | null) {
  if (!el) return
  gsap.to(el, { x: 0, y: 0, duration: 0.6, ease: 'elastic.out(1, 0.4)' })
}

// ── 4. Gradient drift ──────────────────────────────────────────────────────
function initGradientDrift() {
  if (!bgEl.value) return
  if (props.bgType !== 'gradient') return // guard: only run for active gradient type

  const tween = gsap.fromTo(
    bgEl.value,
    { backgroundPosition: '0% 0%' },
    { backgroundPosition: '100% 100%', duration: 12, ease: 'sine.inOut', repeat: -1, yoyo: true },
  )
  tweens.push(tween)
}

// ── 5. Background image animation ─────────────────────────────────────────
// Targets bgImageEl — the dedicated absolutely-positioned image layer —
// so scale/opacity/position changes never affect the hero content.
function initBgAnimation() {
  if (!bgImageEl.value) return
  if (props.bgType !== 'image' || !props.bgImageAnimation || props.bgImageAnimation === 'none')
    return

  const el = bgImageEl.value

  if (props.bgImageAnimation === 'ken-burns-in') {
    gsap.set(el, { scale: 1, transformOrigin: 'center center' })
    tweens.push(
      gsap.to(el, { scale: 1.12, duration: 14, ease: 'sine.inOut', repeat: -1, yoyo: true }),
    )
  } else if (props.bgImageAnimation === 'ken-burns-out') {
    gsap.set(el, { scale: 1.12, transformOrigin: 'center center' })
    tweens.push(gsap.to(el, { scale: 1, duration: 14, ease: 'sine.inOut', repeat: -1, yoyo: true }))
  } else if (props.bgImageAnimation === 'drift') {
    gsap.set(el, { backgroundPosition: '0% 50%' })
    tweens.push(
      gsap.to(el, {
        backgroundPosition: '100% 50%',
        duration: 20,
        ease: 'sine.inOut',
        repeat: -1,
        yoyo: true,
      }),
    )
  } else if (props.bgImageAnimation === 'pulse') {
    tweens.push(
      gsap.to(el, { opacity: 0.75, duration: 3, ease: 'sine.inOut', repeat: -1, yoyo: true }),
    )
  }
}

// ── Init / teardown ────────────────────────────────────────────────────────
onMounted(() => {
  if (heroEl.value) {
    const w = heroEl.value.getBoundingClientRect().width
    const bp = props.breakpoints
    isMobile.value = w <= (bp?.mobile ?? DEFAULT_BREAKPOINTS.mobile)
    isTablet.value = w <= (bp?.tablet ?? DEFAULT_BREAKPOINTS.tablet)
    _ro = new ResizeObserver(_onResize)
    _ro.observe(heroEl.value)
  }

  initEntrance()
  initDotPulse()
  initGradientDrift()
  initBgAnimation()
  initHoverEffect(titleEl.value, props.titleConfig?.interaction?.hover)
  initHoverEffect(subtitleEl.value, props.subtitleConfig?.interaction?.hover)
})

onBeforeUnmount(() => {
  _ro?.disconnect()
  _ro = null
  killAll()
})

// Re-run background animations when relevant props change in the builder
watch(
  () => [props.bgType, props.bgGradient, props.bgImageAnimation],
  () => {
    tweens.forEach(t => t.kill())
    tweens.length = 0
    initGradientDrift()
    initBgAnimation()
  },
)

// Fires once when the video element is mounted (ref goes null → element).
// Needed because browsers check the DOM property `video.muted`, not the
// HTML attribute, before allowing autoplay — so we set it imperatively here.
watch(
  bgVideoEl,
  v => {
    if (!v) return
    v.muted = props.bgVideoMuted !== false
    v.loop = props.bgVideoLoop !== false
    if (props.bgVideoAutoplay !== false) v.play().catch(() => undefined)
  },
  { flush: 'post' },
)

// Sync video element playback state when builder toggles change
watch(
  () => [props.bgVideoAutoplay, props.bgVideoMuted, props.bgVideoLoop],
  () => {
    const v = bgVideoEl.value
    if (!v) return
    v.muted = props.bgVideoMuted !== false
    v.loop = props.bgVideoLoop !== false
    if (props.bgVideoAutoplay !== false) {
      v.play().catch(() => undefined)
    } else {
      v.pause()
    }
  },
)

function elStyle(s: ElementStyle | undefined): Record<string, string> {
  if (!s) return {}
  return Object.fromEntries(
    Object.entries(s).filter(([, v]) => v !== undefined && v !== ''),
  ) as Record<string, string>
}

const alignClass = {
  left: 'items-start text-left',
  center: 'items-center text-center',
  right: 'items-end text-right',
}

// ── TextComponentConfig → CSS object ───────────────────────────────────────

function buildTextStyle(
  config: TextComponentConfig | undefined,
  bp: Breakpoint,
): Record<string, string> {
  if (!config) return {}
  const out: Record<string, string | undefined> = {}
  const { typography: t, layout: l, appearance: a, content: c } = config

  if (t) {
    if (t.fontFamily) out.fontFamily = t.fontFamily
    if (t.fontWeight) out.fontWeight = t.fontWeight
    if (t.color) out.color = t.color
    if (t.fontStyle) out.fontStyle = t.fontStyle
    if (t.textDecoration) out.textDecoration = t.textDecoration
    const fontSize = resolveResponsive(t.fontSize, bp)
    const lineHeight = resolveResponsive(t.lineHeight, bp)
    const letterSpacing = resolveResponsive(t.letterSpacing, bp)
    const alignment = resolveResponsive(t.alignment, bp)
    const wordSpacing = resolveResponsive(t.wordSpacing, bp)
    if (fontSize) out.fontSize = fontSize
    if (lineHeight) out.lineHeight = lineHeight
    if (letterSpacing) out.letterSpacing = letterSpacing
    if (alignment) out.textAlign = alignment
    if (wordSpacing) out.wordSpacing = wordSpacing
    if (t.textShadow) {
      const s = t.textShadow
      out.textShadow = `${s.x}px ${s.y}px ${s.blur}px ${s.color}`
    }
    if (t.textStroke) {
      out['-webkit-text-stroke'] = `${t.textStroke.width} ${t.textStroke.color}`
    }
    if (t.variableFontAxes && Object.keys(t.variableFontAxes).length) {
      out.fontVariationSettings = Object.entries(t.variableFontAxes)
        .map(([axis, val]) => `"${axis}" ${val}`)
        .join(', ')
    }
  }

  if (c) {
    if (c.textTransform) out.textTransform = c.textTransform
    if (c.maxWidth) out.maxWidth = c.maxWidth
  }

  if (l) {
    const margin = resolveResponsive(l.margin, bp)
    const padding = resolveResponsive(l.padding, bp)
    const width = resolveResponsive(l.width, bp)
    if (margin) {
      out.margin = margin
    } else {
      if (l.marginTop) out.marginTop = l.marginTop
      if (l.marginRight) out.marginRight = l.marginRight
      if (l.marginBottom) out.marginBottom = l.marginBottom
      if (l.marginLeft) out.marginLeft = l.marginLeft
    }
    if (padding) {
      out.padding = padding
    } else {
      if (l.paddingTop) out.paddingTop = l.paddingTop
      if (l.paddingRight) out.paddingRight = l.paddingRight
      if (l.paddingBottom) out.paddingBottom = l.paddingBottom
      if (l.paddingLeft) out.paddingLeft = l.paddingLeft
    }
    if (width) out.width = width
  }

  if (a) {
    if (a.background) out.background = a.background
    if (a.borderWidth) out.borderWidth = a.borderWidth
    if (a.borderStyle) out.borderStyle = a.borderStyle
    if (a.borderColor) out.borderColor = a.borderColor
    if (a.borderRadius) out.borderRadius = a.borderRadius
    if (a.opacity !== undefined) out.opacity = String(a.opacity)
    if (a.blendMode) out.mixBlendMode = a.blendMode
  }

  return Object.fromEntries(Object.entries(out).filter(([, v]) => v !== undefined)) as Record<
    string,
    string
  >
}

const titleCssStyle = computed(() => buildTextStyle(props.titleConfig, currentBreakpoint.value))
const subtitleCssStyle = computed(() =>
  buildTextStyle(props.subtitleConfig, currentBreakpoint.value),
)

const titleText = computed(() => props.titleConfig?.content?.text ?? props.title ?? '')
const subtitleText = computed(() => props.subtitleConfig?.content?.text ?? props.subtitle ?? '')

// Only text elements, whatever the stored value (Security model TH-64).
const titleTag = computed(() => textTag(props.titleConfig?.content?.semanticTag, 'h2'))
const subtitleTag = computed(() => textTag(props.subtitleConfig?.content?.semanticTag, 'p'))

const titleHidden = computed(() => {
  const v = props.titleConfig?.responsive
  if (!v) return false
  const bp = currentBreakpoint.value
  return (
    (bp === 'desktop' && !!v.hideOnDesktop) ||
    (bp === 'tablet' && !!v.hideOnTablet) ||
    (bp === 'mobile' && !!v.hideOnMobile)
  )
})

const subtitleHidden = computed(() => {
  const text = subtitleText.value
  if (!text) return true
  if (props.subtitleVisible === false) return true
  const v = props.subtitleConfig?.responsive
  if (!v) return false
  const bp = currentBreakpoint.value
  return (
    (bp === 'desktop' && !!v.hideOnDesktop) ||
    (bp === 'tablet' && !!v.hideOnTablet) ||
    (bp === 'mobile' && !!v.hideOnMobile)
  )
})

const badgeStyle = computed(() => {
  const bg = props.badgeColor ?? 'rgba(255,255,255,0.15)'
  const hasWidth = !!props.badgeBorderWidth
  const hasGradient = !!props.badgeBorderGradient

  return {
    // Gradient border: bg as padding-box, gradient as border-box
    ...(hasGradient && hasWidth
      ? { background: `${bg} padding-box, ${props.badgeBorderGradient} border-box` }
      : { backgroundColor: bg }),
    borderWidth: hasWidth ? props.badgeBorderWidth : undefined,
    borderStyle: hasWidth
      ? hasGradient
        ? 'solid'
        : (props.badgeBorderStyle ?? 'solid')
      : undefined,
    borderColor: hasWidth
      ? hasGradient
        ? 'transparent'
        : (props.badgeBorderColor ?? undefined)
      : undefined,
    borderRadius: props.badgeBorderRadius ?? undefined,
    color: 'white',
  }
})
</script>
