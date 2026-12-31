<script setup lang="ts">
import { calmMotion } from '@/utils/calmMotion'
import { computed, ref, onMounted, onUnmounted, watch } from 'vue'
import { gsap } from 'gsap'
import { textOn } from '@/utils/cssColour'
import type { AnyBlock } from '@/types/tutorial'
import type { HotspotPin } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import { useBuilderUIStore } from '@/stores/builderUI'
import ViewerImageHotspot from '@/components/viewer/blocks/ViewerImageHotspot.vue'

const props = defineProps<{ block: AnyBlock; preview?: boolean }>()

const builder = useBuilderStore()
const builderUI = useBuilderUIStore()

const p = computed(() => props.block.props as Record<string, any>)
const pins = computed<HotspotPin[]>(() => p.value.pins ?? [])
const pinStyle = computed(() => (p.value.pin_style ?? 'dot') as 'dot' | 'numbered')

const resolvedSrc = computed(() => {
  if (p.value.asset_id) return `/media/${p.value.asset_id}`
  if (p.value.src) return p.value.src
  return null
})

// ── Tooltip side ───────────────────────────────────────────────────────────────

function tooltipSide(pin: HotspotPin): 'top' | 'bottom' {
  const side = (p.value.tooltip_side ?? 'auto') as string
  if (side === 'top') return 'top'
  if (side === 'bottom') return 'bottom'
  return pin.y > 50 ? 'top' : 'bottom'
}

// ── Container ref for coordinate math ─────────────────────────────────────────

const containerRef = ref<HTMLElement | null>(null)

function toPercent(e: MouseEvent): { x: number; y: number } | null {
  const el = containerRef.value
  if (!el) return null
  const rect = el.getBoundingClientRect()
  const x = ((e.clientX - rect.left) / rect.width) * 100
  const y = ((e.clientY - rect.top) / rect.height) * 100
  return {
    x: Math.min(100, Math.max(0, x)),
    y: Math.min(100, Math.max(0, y)),
  }
}

// ── Click on image background → add pin ────────────────────────────────────────

function onImageClick(e: MouseEvent) {
  if (props.preview) return
  // Ignore if the click originated from a pin (they stop propagation)
  const coords = toPercent(e)
  if (!coords) return
  const newPin: HotspotPin = {
    id: crypto.randomUUID(),
    x: coords.x,
    y: coords.y,
    label: 'New pin',
    description: '',
  }
  builder.updateProp(props.block.id, 'pins', [...pins.value, newPin])
}

// ── Click on existing pin → focus in drawer ────────────────────────────────────

function onPinClick(e: MouseEvent, pin: HotspotPin) {
  e.stopPropagation()
  if (props.preview) return
  builderUI.showDrawer(props.block)
  builderUI.focusedPinId = pin.id
}

// ── Drag to reposition ─────────────────────────────────────────────────────────

const draggingId = ref<string | null>(null)
const hoveredPinId = ref<string | null>(null)

// ── GSAP pulse rings ───────────────────────────────────────────────────────────

const pulseRefs = ref<Record<string, HTMLElement>>({})
const tweens: gsap.core.Tween[] = []

function setPulseRef(el: HTMLElement | null, pinId: string) {
  if (el) pulseRefs.value[pinId] = el
}

function startPulses() {
  tweens.forEach(t => t.kill())
  tweens.length = 0
  if (calmMotion()) return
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
}

onMounted(startPulses)
// Restart when pins are added/removed so new rings get animated
watch(
  () => pins.value.map(p => p.id).join(','),
  () => {
    // nextTick handled by Vue's template update before watch fires
    setTimeout(startPulses, 50)
  },
)
onUnmounted(() => {
  tweens.forEach(t => t.kill())
  tweens.length = 0
})

function onPinMousedown(e: MouseEvent, pin: HotspotPin) {
  if (props.preview) return
  e.stopPropagation()
  e.preventDefault()
  draggingId.value = pin.id

  function onMove(mv: MouseEvent) {
    if (!draggingId.value) return
    const coords = toPercent(mv)
    if (!coords) return
    const updated = pins.value.map(p =>
      p.id === draggingId.value ? { ...p, x: coords.x, y: coords.y } : p,
    )
    builder.updateProp(props.block.id, 'pins', updated)
  }

  function onUp() {
    draggingId.value = null
    window.removeEventListener('mousemove', onMove)
    window.removeEventListener('mouseup', onUp)
  }

  window.addEventListener('mousemove', onMove)
  window.addEventListener('mouseup', onUp)
}

// ── Delete pin ─────────────────────────────────────────────────────────────────

function deletePin(e: MouseEvent, pinId: string) {
  e.stopPropagation()
  builder.updateProp(
    props.block.id,
    'pins',
    pins.value.filter(p => p.id !== pinId),
  )
}
</script>

<template>
  <!-- Preview mode: delegate to full viewer (pins + tooltips) -->
  <ViewerImageHotspot v-if="preview" :block="block" />

  <!-- Edit mode -->
  <div v-else class="w-full">
    <!-- Instruction banner -->
    <p class="mb-2 px-1 font-sans text-[12.5px] text-b-muted">
      Click image to add pin · Drag pins to reposition
    </p>

    <!-- Empty state -->
    <div
      v-if="!resolvedSrc"
      class="grid h-[200px] place-items-center rounded-brand border border-dashed border-b-subtle font-sans text-[13.5px] text-b-muted"
    >
      Choose an image in the panel →
    </div>

    <!-- Image + interactive pins -->
    <div
      v-else
      ref="containerRef"
      class="relative w-full select-none rounded-brand overflow-visible"
      :class="draggingId ? 'cursor-grabbing' : 'cursor-crosshair'"
      @click="onImageClick"
    >
      <img
        :src="resolvedSrc"
        :alt="p.alt || ''"
        class="w-full block rounded-brand pointer-events-none"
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
            tooltipSide(pin) === 'top' ? 'bottom-full mb-3' : 'top-full mt-3',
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
              <p class="text-[12px] font-semibold text-b-ink leading-tight">{{ pin.label }}</p>
              <p v-if="pin.description" class="text-[12px] text-b-muted mt-0.5 leading-snug">
                {{ pin.description }}
              </p>
            </div>
          </div>
          <div
            class="absolute left-1/2 -translate-x-1/2 w-0 h-0"
            :class="
              tooltipSide(pin) === 'top'
                ? 'top-full border-l-[6px] border-l-transparent border-r-[6px] border-r-transparent border-t-[6px] border-t-white'
                : 'bottom-full border-l-[6px] border-l-transparent border-r-[6px] border-r-transparent border-b-[6px] border-b-white'
            "
          />
        </div>

        <!-- Pin button -->
        <div
          class="relative flex items-center justify-center rounded-full text-[12px] font-bold shadow-md ring-2 ring-b-card transition-transform"
          :class="[
            draggingId === pin.id ? 'scale-110' : 'hover:scale-110',
            'cursor-grab active:cursor-grabbing',
          ]"
          :style="{
            width: '26px',
            height: '26px',
            backgroundColor: pin.color || 'var(--brand-primary)',
            color: textOn(pin.color || 'var(--brand-primary)', 'white'),
          }"
          :title="pin.label"
          @mousedown="onPinMousedown($event, pin)"
          @click="onPinClick($event, pin)"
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

        <!-- Delete badge (shown on group hover, hidden while dragging) -->
        <button
          v-if="!draggingId"
          class="absolute -top-3 -right-3 focus-visible:opacity-100 size-6 rounded-full bg-st-danger text-b-card flex items-center justify-center transition-opacity z-20"
          :class="hoveredPinId === pin.id ? 'opacity-100' : 'opacity-0'"
          title="Remove pin"
          @click="deletePin($event, pin.id)"
          @mousedown.stop
        >
          <AppIcon icon="close" class="text-[12px] leading-none" />
        </button>
      </div>
    </div>
  </div>
</template>
