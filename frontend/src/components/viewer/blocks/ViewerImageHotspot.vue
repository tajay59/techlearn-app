<script setup lang="ts">
import { textOn } from '@/utils/cssColour'
import { computed, ref, onMounted, onUnmounted } from 'vue'
import { gsap } from 'gsap'
import type { AnyBlock } from '@/types/tutorial'
import type { HotspotPin } from '@/types/blocks'

const props = defineProps<{ block: AnyBlock }>()

const p = computed(() => props.block.props as Record<string, any>)

const resolvedSrc = computed(() => {
  if (p.value.asset_id) return `/media/${p.value.asset_id}`
  if (p.value.src) return p.value.src
  return null
})

const pins = computed<HotspotPin[]>(() => p.value.pins ?? [])
const pinStyle = computed(() => (p.value.pin_style ?? 'dot') as 'dot' | 'numbered')
const tooltipSideGlobal = computed(
  () => (p.value.tooltip_side ?? 'auto') as 'top' | 'bottom' | 'auto',
)

function resolvedTooltipSide(pin: HotspotPin): 'top' | 'bottom' {
  if (tooltipSideGlobal.value === 'top') return 'top'
  if (tooltipSideGlobal.value === 'bottom') return 'bottom'
  return pin.y > 50 ? 'top' : 'bottom'
}

const hoveredPinId = ref<string | null>(null)

// ── GSAP pulse rings ───────────────────────────────────────────────────────────

const pulseRefs = ref<Record<string, HTMLElement>>({})
const tweens: gsap.core.Tween[] = []

function setPulseRef(el: HTMLElement | null, pinId: string) {
  if (el) pulseRefs.value[pinId] = el
}

onMounted(() => {
  // Stagger start times so all pins don't pulse in sync
  pins.value.forEach((pin, i) => {
    const el = pulseRefs.value[pin.id]
    if (!el) return
    const tween = gsap.fromTo(
      el,
      { scale: 1, opacity: 0.6 },
      {
        scale: 2.4,
        opacity: 0,
        duration: 1.8,
        ease: 'power2.out',
        repeat: -1,
        delay: i * 0.4,
      },
    )
    tweens.push(tween)
  })
})

onUnmounted(() => {
  tweens.forEach(t => t.kill())
  tweens.length = 0
})
</script>

<template>
  <div class="w-full">
    <!-- Empty state -->
    <div
      v-if="!resolvedSrc"
      class="flex flex-col items-center justify-center gap-2 bg-b-surface2 rounded-brand"
      style="height: 200px"
    >
      <AppIcon icon="touch_app" class="text-4xl text-b-faint" />
      <span class="text-xs text-b-muted">{{ p.alt || 'No image selected' }}</span>
    </div>

    <!-- Image + pins -->
    <div
      v-else
      class="relative w-full select-none overflow-visible"
      style="display: inline-block; width: 100%"
    >
      <img
        :src="resolvedSrc"
        :alt="p.alt || ''"
        class="w-full block rounded-brand"
        draggable="false"
      />

      <!-- Pins -->
      <div
        v-for="(pin, idx) in pins"
        :key="pin.id"
        class="absolute"
        style="transform: translate(-50%, -50%); z-index: 10"
        :style="{ left: pin.x + '%', top: pin.y + '%' }"
        @mouseenter="hoveredPinId = pin.id"
        @mouseleave="hoveredPinId = null"
      >
        <!-- Tooltip (shown while this pin is hovered) -->
        <div
          v-if="pin.label"
          class="absolute pointer-events-none transition-opacity duration-150"
          :class="[
            resolvedTooltipSide(pin) === 'top' ? 'bottom-full mb-3' : 'top-full mt-3',
            hoveredPinId === pin.id ? 'opacity-100' : 'opacity-0',
          ]"
          style="left: 50%; transform: translateX(-50%); min-width: 120px; max-width: 200px"
        >
          <div
            class="bg-b-card rounded-brand shadow-lg border border-b-border overflow-hidden text-left"
            style="max-width: 200px"
          >
            <img
              v-if="pin.image_asset_id"
              :src="`/media/${pin.image_asset_id}`"
              alt=""
              style="width: 200px; max-height: 120px; object-fit: cover; display: block"
            />
            <div class="px-3 py-2">
              <p class="text-[13px] font-semibold leading-tight text-b-ink">{{ pin.label }}</p>
              <p v-if="pin.description" class="text-[12px] text-b-muted mt-0.5 leading-snug">
                {{ pin.description }}
              </p>
            </div>
          </div>
          <div
            class="absolute left-1/2 -translate-x-1/2 w-0 h-0"
            :class="
              resolvedTooltipSide(pin) === 'top'
                ? 'top-full border-l-[6px] border-l-transparent border-r-[6px] border-r-transparent border-t-[6px] border-t-b-card'
                : 'bottom-full border-l-[6px] border-l-transparent border-r-[6px] border-r-transparent border-b-[6px] border-b-b-card'
            "
          />
        </div>

        <!-- Pin dot / number -->
        <div
          class="relative flex items-center justify-center rounded-full text-[12px] font-bold shadow-md ring-2 ring-white cursor-pointer"
          :style="{
            width: '26px',
            height: '26px',
            backgroundColor: pin.color || 'var(--brand-primary)',
            color: textOn(pin.color || 'var(--brand-primary)', 'white'),
          }"
        >
          <span v-if="pinStyle === 'numbered'">{{ idx + 1 }}</span>
          <span v-else class="w-2 h-2 rounded-full bg-b-card block" />
          <span
            :ref="el => setPulseRef(el as HTMLElement | null, pin.id)"
            class="absolute inset-0 rounded-full pointer-events-none"
            style="will-change: transform, opacity"
            :style="{ backgroundColor: pin.color || 'var(--brand-primary)' }"
          />
        </div>
      </div>
    </div>

    <!-- Caption -->
    <p v-if="p.alt && resolvedSrc" class="mt-2.5 text-center text-[13px] text-b-muted">
      {{ p.alt }}
    </p>
  </div>
</template>
