<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'
import ChoiceBar from './parts/ChoiceBar.vue'
import SwitchRow from './parts/SwitchRow.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)

function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

// ── Slides ─────────────────────────────────────────────────────────────────────

const slides = computed(() => (p.value.slides as any[]) ?? [])

function addSlide() {
  update('slides', [
    ...slides.value,
    {
      id: crypto.randomUUID(),
      assetId: '',
      src: '',
      alt: '',
      caption: '',
      overlayEnabled: false,
      authorName: '',
      authorSubtitle: '',
      avatarAssetId: '',
    },
  ])
}

function removeSlide(i: number) {
  const arr = [...slides.value]
  arr.splice(i, 1)
  update('slides', arr)
}

function moveSlide(i: number, dir: -1 | 1) {
  const arr = [...slides.value]
  const j = i + dir
  if (j < 0 || j >= arr.length) return
  ;[arr[i], arr[j]] = [arr[j], arr[i]]
  update('slides', arr)
}

function updateSlide(i: number, key: string, val: unknown) {
  update(
    'slides',
    slides.value.map((s: any, idx: number) => (idx === i ? { ...s, [key]: val } : s)),
  )
}

// ── Asset picker ───────────────────────────────────────────────────────────────

const pickerTarget = ref<{ slideIndex: number; field: 'image' | 'avatar' } | null>(null)
const pickerOpen = ref(false)

function openPicker(slideIndex: number, field: 'image' | 'avatar') {
  pickerTarget.value = { slideIndex, field }
  pickerOpen.value = true
}

function onPickerSelect(assetId: string, alt = '') {
  if (!pickerTarget.value) return
  const { slideIndex, field } = pickerTarget.value
  if (field === 'image') {
    // The library's words, unless this picture has its own
    const slide = slides.value[slideIndex]
    if (alt && (!slide?.alt || assetId !== slide.assetId)) updateSlide(slideIndex, 'alt', alt)
    updateSlide(slideIndex, 'assetId', assetId)
    updateSlide(slideIndex, 'src', '')
  } else {
    updateSlide(slideIndex, 'avatarAssetId', assetId)
  }
  pickerOpen.value = false
  pickerTarget.value = null
}

const DIRECTION_OPTIONS = [
  { value: 'horizontal', label: 'Horizontal' },
  { value: 'vertical', label: 'Vertical' },
] as const
</script>

<template>
  <VSheet class="flex-1 overflow-y-auto flex flex-col">
    <VTabs v-model="tab" color="primary" density="compact">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>
    <VDivider />

    <VTabsWindow v-model="tab" class="flex-1">
      <!-- ══════════════════════════════════════════════
            COMPONENT TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="component" class="flex flex-col">
        <!-- Slides -->
        <div class="px-4 pt-3 pb-2">
          <div class="flex items-center justify-between mb-2">
            <div class="insp-group">Slides ({{ slides.length }})</div>
            <button type="button" class="btn btn-sm" @click="addSlide">
              <AppIcon icon="add" size="16" />Add slide
            </button>
          </div>

          <div
            v-if="slides.length === 0"
            class="text-[12px] text-b-muted text-center py-6 border border-dashed border-b-border rounded-brand"
          >
            No slides yet. Add your first slide above.
          </div>

          <VExpansionPanels v-else multiple variant="accordion">
            <VExpansionPanel v-for="(slide, i) in slides" :key="slide.id" elevation="0">
              <VExpansionPanelTitle class="py-2! px-3!">
                <div class="flex items-center gap-2 min-w-0 flex-1">
                  <div
                    v-if="slide.assetId || slide.src"
                    class="w-8 h-8 rounded-chip overflow-hidden shrink-0 bg-b-surface2 border border-b-border"
                  >
                    <img
                      :src="slide.assetId ? `/media/${slide.assetId}` : slide.src"
                      class="w-full h-full object-cover"
                      alt=""
                    />
                  </div>
                  <div
                    v-else
                    class="w-8 h-8 rounded-chip bg-b-surface2 border border-b-border flex items-center justify-center shrink-0"
                  >
                    <AppIcon icon="image" size="14" class="text-b-muted" />
                  </div>
                  <span class="text-[12px] truncate text-b-ink2">
                    {{ slide.authorName || slide.alt || `Slide ${i + 1}` }}
                  </span>
                </div></VExpansionPanelTitle
              >
              <div class="insp-actions">
                <button
                  type="button"
                  class="insp-icon"
                  title="Move up"
                  aria-label="Move up"
                  :disabled="i === 0"
                  @click="moveSlide(i, -1)"
                >
                  <AppIcon icon="arrow_upward" size="16" />
                </button>
                <button
                  type="button"
                  class="insp-icon"
                  title="Move down"
                  aria-label="Move down"
                  :disabled="i === slides.length - 1"
                  @click="moveSlide(i, 1)"
                >
                  <AppIcon icon="arrow_downward" size="16" />
                </button>
                <button
                  type="button"
                  class="insp-icon insp-remove"
                  title="Remove slide"
                  aria-label="Remove slide"
                  @click="removeSlide(i)"
                >
                  <AppIcon icon="delete" size="16" />
                </button>
              </div>

              <VExpansionPanelText class="px-3! pt-0! pb-3!">
                <div class="space-y-3">
                  <!-- Image source -->
                  <div>
                    <div class="insp-label">Image</div>
                    <div
                      v-if="slide.assetId"
                      class="relative rounded-brand overflow-hidden border border-b-border bg-b-surface mb-1.5"
                    >
                      <img
                        :src="`/media/${slide.assetId}`"
                        class="w-full h-20 object-cover"
                        alt=""
                      />
                      <button
                        type="button"
                        class="insp-icon insp-remove absolute top-1 right-1 bg-b-card"
                        title="Clear image"
                        aria-label="Clear image"
                        @click="
                          () => {
                            updateSlide(i, 'assetId', '')
                            updateSlide(i, 'src', '')
                          }
                        "
                      >
                        <AppIcon icon="close" size="16" />
                      </button>
                    </div>
                    <button type="button" class="btn btn-sm w-full" @click="openPicker(i, 'image')">
                      <AppIcon icon="image" size="16" />{{
                        slide.assetId ? 'Change image…' : 'Choose from library…'
                      }}
                    </button>
                    <div class="insp-label">Or external URL</div>
                    <VTextField
                      aria-label="Or external URL"
                      :model-value="slide.src ?? ''"
                      density="compact"
                      hide-details
                      placeholder="https://example.com/image.jpg"
                      @update:model-value="
                        v => {
                          updateSlide(i, 'src', v)
                          if (v) updateSlide(i, 'assetId', '')
                        }
                      "
                    />
                  </div>

                  <!-- Alt + Caption -->
                  <div>
                    <div class="insp-label">Alt text</div>
                    <VTextField
                      aria-label="Alt text"
                      :model-value="slide.alt ?? ''"
                      density="compact"
                      hide-details
                      placeholder="Describe the image"
                      @update:model-value="v => updateSlide(i, 'alt', v)"
                    />
                  </div>
                  <div>
                    <div class="insp-label">Caption</div>
                    <VTextField
                      aria-label="Caption"
                      :model-value="slide.caption ?? ''"
                      density="compact"
                      hide-details
                      placeholder="Slide caption (optional)"
                      @update:model-value="v => updateSlide(i, 'caption', v)"
                    />
                  </div>

                  <!-- Author overlay -->
                  <VDivider />
                  <SwitchRow
                    label="Author overlay"
                    :on="slide.overlayEnabled ?? false"
                    @change="v => updateSlide(i, 'overlayEnabled', v)"
                  />

                  <template v-if="slide.overlayEnabled">
                    <div>
                      <div class="insp-label">Author name</div>
                      <VTextField
                        aria-label="Author name"
                        :model-value="slide.authorName ?? ''"
                        density="compact"
                        hide-details
                        placeholder="Name"
                        @update:model-value="v => updateSlide(i, 'authorName', v)"
                      />
                    </div>
                    <div>
                      <div class="insp-label">Subtitle</div>
                      <VTextField
                        aria-label="Subtitle"
                        :model-value="slide.authorSubtitle ?? ''"
                        density="compact"
                        hide-details
                        placeholder="Role / Location"
                        @update:model-value="v => updateSlide(i, 'authorSubtitle', v)"
                      />
                    </div>
                    <div>
                      <div class="insp-label">Avatar</div>
                      <div v-if="slide.avatarAssetId" class="flex items-center gap-2 mb-1.5">
                        <img
                          :src="`/media/${slide.avatarAssetId}`"
                          class="w-8 h-8 rounded-full object-cover border border-b-border"
                          alt=""
                        />
                        <button
                          type="button"
                          class="insp-action"
                          @click="updateSlide(i, 'avatarAssetId', '')"
                        >
                          Remove
                        </button>
                      </div>
                      <button
                        type="button"
                        class="btn btn-sm w-full"
                        @click="openPicker(i, 'avatar')"
                      >
                        <AppIcon icon="person" size="16" />{{
                          slide.avatarAssetId ? 'Change avatar…' : 'Choose avatar…'
                        }}
                      </button>
                    </div>
                  </template>
                </div>
              </VExpansionPanelText>
            </VExpansionPanel>
          </VExpansionPanels>
        </div>

        <!-- Shared asset picker -->
        <AssetPickerDialog
          v-model="pickerOpen"
          :types="['image']"
          :tutorial-id="builder.tutorialId ?? undefined"
          :block-id="block.id"
          @select="onPickerSelect"
        />

        <VDivider />

        <!-- Carousel settings -->
        <div class="px-4 pt-3 pb-4 space-y-3">
          <div class="insp-group">Carousel settings</div>

          <!-- Direction -->
          <div>
            <div class="insp-label">Direction</div>
            <ChoiceBar
              label="Direction"
              :model-value="p.direction ?? 'horizontal'"
              :options="DIRECTION_OPTIONS"
              @update:model-value="v => update('direction', v)"
            />
          </div>

          <!-- Height -->
          <div>
            <div class="insp-label">Height</div>
            <VTextField
              aria-label="Height"
              :model-value="(p.carouselHeight as string) ?? ''"
              density="compact"
              hide-details
              placeholder="400px"
              @update:model-value="v => update('carouselHeight', v)"
            />
          </div>

          <!-- Show arrows -->
          <SwitchRow
            label="Show arrows"
            :on="p.showArrows !== false"
            @change="v => update('showArrows', v)"
          />

          <!-- Show delimiters -->
          <SwitchRow
            label="Show delimiters"
            :on="p.showDelimiters !== false"
            @change="v => update('showDelimiters', v)"
          />

          <!-- Progress bar -->
          <SwitchRow
            label="Progress bar"
            :on="!!p.progressBar"
            @change="v => update('progressBar', v)"
          />
          <div v-if="p.progressBar">
            <div class="insp-label">Progress bar color</div>
            <VTextField
              aria-label="Progress bar color"
              :model-value="(p.progressColor as string) ?? ''"
              density="compact"
              hide-details
              placeholder="#ef4444"
              @update:model-value="v => update('progressColor', v)"
            />
          </div>

          <!-- Auto-cycle -->
          <SwitchRow label="Auto-cycle" :on="!!p.cycle" @change="v => update('cycle', v)" />
          <div v-if="p.cycle">
            <div class="insp-label">Interval (ms)</div>
            <VTextField
              aria-label="Interval (ms)"
              :model-value="String(p.interval ?? 3000)"
              density="compact"
              hide-details
              placeholder="3000"
              @update:model-value="v => update('interval', Number(v) || 3000)"
            />
          </div>
        </div>
      </VTabsWindowItem>

      <!-- ══════════════════════════════════════════════
            CONTAINER TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="container">
        <PanelContainerStyle :block="block" />
      </VTabsWindowItem>
    </VTabsWindow>
  </VSheet>
</template>
