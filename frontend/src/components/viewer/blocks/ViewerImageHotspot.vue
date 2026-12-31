<script setup lang="ts">
import { textOn } from '@/utils/cssColour'
import { computed, onMounted, onUnmounted, ref } from 'vue'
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

// A card opens under the pointer or on keyboard focus, and stays open after a
// click or a tap. Escape closes it, wherever the focus is.
const pointedId = ref<string | null>(null)
const pinnedId = ref<string | null>(null)
const openId = computed(() => pinnedId.value ?? pointedId.value)

function close() {
  pointedId.value = null
  pinnedId.value = null
}

function onFocus(e: FocusEvent, pin: HotspotPin) {
  if ((e.target as HTMLElement).matches(':focus-visible')) {
    pinnedId.value = null
    pointedId.value = pin.id
  }
}

/** With the number, where the pin shows it: people who speak to their computer say what they see. */
function pinName(pin: HotspotPin, idx: number): string {
  if (!pin.label) return `Point ${idx + 1}`
  return pinStyle.value === 'numbered' ? `${idx + 1}. ${pin.label}` : pin.label
}

function onClick(e: MouseEvent, pin: HotspotPin) {
  const byKeyboard = e.detail === 0
  if (pinnedId.value === pin.id || (byKeyboard && openId.value === pin.id)) return close()
  pinnedId.value = pin.id
}

/** A click or a tap elsewhere closes the card. */
function onPointerDown(e: PointerEvent) {
  if (pinnedId.value && !(e.target as HTMLElement).closest?.('[data-hotspot]')) close()
}
function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && openId.value) close()
}

// The pins draw the eye once, when the picture comes into view
const picture = ref<HTMLElement | null>(null)
const seen = ref(false)
let observer: IntersectionObserver | undefined

onMounted(() => {
  document.addEventListener('pointerdown', onPointerDown)
  document.addEventListener('keydown', onKeydown)
  if (!picture.value || !('IntersectionObserver' in window)) return
  observer = new IntersectionObserver(
    entries => {
      if (!entries.some(e => e.isIntersecting)) return
      seen.value = true
      observer?.disconnect()
    },
    { threshold: 0.4 },
  )
  observer.observe(picture.value)
})

onUnmounted(() => {
  document.removeEventListener('pointerdown', onPointerDown)
  document.removeEventListener('keydown', onKeydown)
  observer?.disconnect()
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
    <div v-else ref="picture" class="relative w-full select-none">
      <img
        :src="resolvedSrc"
        :alt="p.alt || ''"
        class="w-full block rounded-brand"
        draggable="false"
      />

      <div
        v-for="(pin, idx) in pins"
        :key="pin.id"
        data-hotspot
        class="contents"
        @mouseenter="pointedId = pin.id"
        @mouseleave="pointedId = null"
      >
        <button
          type="button"
          class="pin absolute z-10 grid size-[26px] -translate-1/2 cursor-pointer place-items-center rounded-full text-[12px] font-bold shadow-md ring-2 ring-white"
          :style="{
            left: pin.x + '%',
            top: pin.y + '%',
            backgroundColor: pin.color || 'var(--brand-primary)',
            color: textOn(pin.color || 'var(--brand-primary)', 'white'),
          }"
          :aria-label="pinName(pin, idx)"
          :aria-expanded="openId === pin.id"
          :aria-controls="openId === pin.id ? `${block.id}-${pin.id}` : undefined"
          @focus="onFocus($event, pin)"
          @blur="pointedId = null"
          @click="onClick($event, pin)"
        >
          <span
            v-if="seen"
            class="pulse absolute inset-0 rounded-full"
            :style="{
              backgroundColor: pin.color || 'var(--brand-primary)',
              animationDelay: `${Math.min(idx, 5) * 0.2}s`,
            }"
          />
          <span v-if="pinStyle === 'numbered'" class="relative">{{ idx + 1 }}</span>
          <span v-else class="relative size-2 rounded-full bg-current" />
        </button>

        <!-- Beside its pin, and never past the picture's sides. The padding joins
             the two, so the pointer can move onto the card. -->
        <div
          v-if="openId === pin.id && (pin.label || pin.description)"
          :id="`${block.id}-${pin.id}`"
          class="card absolute z-20"
          :class="resolvedTooltipSide(pin) === 'top' ? 'pb-2' : 'pt-2'"
          :style="{
            '--x': pin.x + '%',
            ...(resolvedTooltipSide(pin) === 'top'
              ? { bottom: `calc(${100 - pin.y}% + 13px)` }
              : { top: `calc(${pin.y}% + 13px)` }),
          }"
        >
          <div
            class="overflow-hidden rounded-brand border border-b-border bg-b-card text-left shadow-lg"
          >
            <img
              v-if="pin.image_asset_id"
              :src="`/media/${pin.image_asset_id}`"
              alt=""
              class="block max-h-[120px] w-full object-cover"
            />
            <div class="px-3 py-2">
              <p class="text-[14px] font-semibold leading-tight text-b-ink">{{ pin.label }}</p>
              <p v-if="pin.description" class="mt-0.5 text-[13px] leading-snug text-b-ink2">
                {{ pin.description }}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Caption -->
    <p v-if="p.alt && resolvedSrc" class="mt-2.5 text-center text-[13px] text-b-muted">
      {{ p.alt }}
    </p>
  </div>
</template>

<style scoped>
.card {
  --w: min(220px, 100%);
  width: var(--w);
  left: clamp(0px, calc(var(--x) - var(--w) / 2), calc(100% - var(--w)));
}

/* Easier to hit with a finger than it looks */
.pin::after {
  content: '';
  position: absolute;
  inset: -9px;
  border-radius: 9999px;
}

.pulse {
  animation: pin-pulse 1.6s ease-out 2 both;
}
@keyframes pin-pulse {
  from {
    transform: scale(1);
    opacity: 0.6;
  }
  to {
    transform: scale(2.4);
    opacity: 0;
  }
}
@media (prefers-reduced-motion: reduce) {
  .pulse {
    display: none;
  }
}
</style>
