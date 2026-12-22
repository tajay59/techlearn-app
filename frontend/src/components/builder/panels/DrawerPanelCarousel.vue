<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'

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

function onPickerSelect(assetId: string) {
  if (!pickerTarget.value) return
  const { slideIndex, field } = pickerTarget.value
  if (field === 'image') {
    updateSlide(slideIndex, 'assetId', assetId)
    updateSlide(slideIndex, 'src', '')
  } else {
    updateSlide(slideIndex, 'avatarAssetId', assetId)
  }
  pickerOpen.value = false
  pickerTarget.value = null
}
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
            <div class="text-[11px] text-gray-500">Slides ({{ slides.length }})</div>
            <VBtn size="x-small" variant="tonal" color="primary" @click="addSlide">
              <AppIcon icon="add" class="text-[14px] mr-1" />
              Add slide
            </VBtn>
          </div>

          <div
            v-if="slides.length === 0"
            class="text-[11px] text-gray-400 text-center py-6 border border-dashed border-gray-200 rounded-xl"
          >
            No slides yet. Add your first slide above.
          </div>

          <VExpansionPanels v-else multiple variant="accordion">
            <VExpansionPanel v-for="(slide, i) in slides" :key="slide.id" elevation="0">
              <VExpansionPanelTitle class="py-2! px-3!">
                <div class="flex items-center gap-2 min-w-0 flex-1">
                  <div
                    v-if="slide.assetId || slide.src"
                    class="w-8 h-8 rounded overflow-hidden shrink-0 bg-gray-100 border border-gray-200"
                  >
                    <img
                      :src="slide.assetId ? `/media/${slide.assetId}` : slide.src"
                      class="w-full h-full object-cover"
                      alt=""
                    />
                  </div>
                  <div
                    v-else
                    class="w-8 h-8 rounded bg-gray-100 border border-gray-200 flex items-center justify-center shrink-0"
                  >
                    <AppIcon icon="image" size="14" class="text-gray-300" />
                  </div>
                  <span class="text-[12px] truncate text-gray-700">
                    {{ slide.authorName || slide.alt || `Slide ${i + 1}` }}
                  </span>
                </div>
                <div class="flex items-center gap-0.5 ml-2 shrink-0" @click.stop>
                  <VBtn
                    icon
                    size="x-small"
                    variant="plain"
                    :disabled="i === 0"
                    @click="moveSlide(i, -1)"
                  >
                    <AppIcon icon="arrow_upward" size="14" />
                  </VBtn>
                  <VBtn
                    icon
                    size="x-small"
                    variant="plain"
                    :disabled="i === slides.length - 1"
                    @click="moveSlide(i, 1)"
                  >
                    <AppIcon icon="arrow_downward" size="14" />
                  </VBtn>
                  <VBtn icon size="x-small" variant="plain" color="error" @click="removeSlide(i)">
                    <AppIcon icon="delete" size="14" />
                  </VBtn>
                </div>
              </VExpansionPanelTitle>

              <VExpansionPanelText class="px-3! pt-0! pb-3!">
                <div class="space-y-3">
                  <!-- Image source -->
                  <div>
                    <div class="text-[10px] text-gray-400 mb-1">Image</div>
                    <div
                      v-if="slide.assetId"
                      class="relative rounded-lg overflow-hidden border border-gray-200 bg-gray-50 mb-1.5"
                    >
                      <img
                        :src="`/media/${slide.assetId}`"
                        class="w-full h-20 object-cover"
                        alt=""
                      />
                      <VBtn
                        icon
                        size="x-small"
                        variant="elevated"
                        class="absolute top-1 right-1 bg-white! text-gray-500"
                        @click="
                          () => {
                            updateSlide(i, 'assetId', '')
                            updateSlide(i, 'src', '')
                          }
                        "
                      >
                        <AppIcon icon="close" size="12" />
                      </VBtn>
                    </div>
                    <VBtn
                      variant="outlined"
                      size="small"
                      class="w-full border-neutral-300 text-gray-600 justify-start mb-1.5"
                      @click="openPicker(i, 'image')"
                    >
                      <AppIcon icon="image" size="14" class="mr-1" />
                      {{ slide.assetId ? 'Change image…' : 'Choose from library…' }}
                    </VBtn>
                    <div class="text-[10px] text-gray-400 mb-0.5">Or external URL</div>
                    <VTextField
                      :model-value="slide.src ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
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
                    <div class="text-[10px] text-gray-400 mb-0.5">Alt text</div>
                    <VTextField
                      :model-value="slide.alt ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="Describe the image"
                      @update:model-value="v => updateSlide(i, 'alt', v)"
                    />
                  </div>
                  <div>
                    <div class="text-[10px] text-gray-400 mb-0.5">Caption</div>
                    <VTextField
                      :model-value="slide.caption ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="Slide caption (optional)"
                      @update:model-value="v => updateSlide(i, 'caption', v)"
                    />
                  </div>

                  <!-- Author overlay -->
                  <VDivider />
                  <div class="flex items-center justify-between">
                    <span class="text-[11px] text-gray-600">Author overlay</span>
                    <VSwitch
                      :model-value="slide.overlayEnabled ?? false"
                      density="compact"
                      hide-details
                      color="primary"
                      inset
                      @update:model-value="v => updateSlide(i, 'overlayEnabled', v)"
                    />
                  </div>

                  <template v-if="slide.overlayEnabled">
                    <div>
                      <div class="text-[10px] text-gray-400 mb-0.5">Author name</div>
                      <VTextField
                        :model-value="slide.authorName ?? ''"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-xl border-neutral-300 overflow-hidden"
                        placeholder="Name"
                        @update:model-value="v => updateSlide(i, 'authorName', v)"
                      />
                    </div>
                    <div>
                      <div class="text-[10px] text-gray-400 mb-0.5">Subtitle</div>
                      <VTextField
                        :model-value="slide.authorSubtitle ?? ''"
                        density="compact"
                        variant="solo-inverted"
                        flat
                        hide-details
                        class="border rounded-xl border-neutral-300 overflow-hidden"
                        placeholder="Role / Location"
                        @update:model-value="v => updateSlide(i, 'authorSubtitle', v)"
                      />
                    </div>
                    <div>
                      <div class="text-[10px] text-gray-400 mb-1">Avatar</div>
                      <div v-if="slide.avatarAssetId" class="flex items-center gap-2 mb-1.5">
                        <img
                          :src="`/media/${slide.avatarAssetId}`"
                          class="w-8 h-8 rounded-full object-cover border border-gray-200"
                          alt=""
                        />
                        <VBtn
                          size="x-small"
                          variant="plain"
                          class="text-gray-400 px-0!"
                          @click="updateSlide(i, 'avatarAssetId', '')"
                          >Remove</VBtn
                        >
                      </div>
                      <VBtn
                        variant="outlined"
                        size="small"
                        class="w-full border-neutral-300 text-gray-600 justify-start"
                        @click="openPicker(i, 'avatar')"
                      >
                        <AppIcon icon="person" size="14" class="mr-1" />
                        {{ slide.avatarAssetId ? 'Change avatar…' : 'Choose avatar…' }}
                      </VBtn>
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
          <div class="text-[11px] text-gray-500">Carousel settings</div>

          <!-- Direction -->
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Direction</div>
            <VBtnToggle
              :model-value="p.direction ?? 'horizontal'"
              mandatory
              density="compact"
              variant="outlined"
              divided
              rounded="lg"
              class="w-full"
              @update:model-value="v => update('direction', v)"
            >
              <VBtn value="horizontal" class="flex-1 text-xs">Horizontal</VBtn>
              <VBtn value="vertical" class="flex-1 text-xs">Vertical</VBtn>
            </VBtnToggle>
          </div>

          <!-- Height -->
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Height</div>
            <VTextField
              :model-value="(p.carouselHeight as string) ?? ''"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="400px"
              @update:model-value="v => update('carouselHeight', v)"
            />
          </div>

          <!-- Show arrows -->
          <div class="flex items-center justify-between">
            <span class="text-[11px] text-gray-600">Show arrows</span>
            <VSwitch
              :model-value="p.showArrows !== false"
              density="compact"
              hide-details
              color="primary"
              inset
              @update:model-value="v => update('showArrows', v)"
            />
          </div>

          <!-- Show delimiters -->
          <div class="flex items-center justify-between">
            <span class="text-[11px] text-gray-600">Show delimiters</span>
            <VSwitch
              :model-value="p.showDelimiters !== false"
              density="compact"
              hide-details
              color="primary"
              inset
              @update:model-value="v => update('showDelimiters', v)"
            />
          </div>

          <!-- Progress bar -->
          <div class="flex items-center justify-between">
            <span class="text-[11px] text-gray-600">Progress bar</span>
            <VSwitch
              :model-value="!!p.progressBar"
              density="compact"
              hide-details
              color="primary"
              inset
              @update:model-value="v => update('progressBar', v)"
            />
          </div>
          <div v-if="p.progressBar">
            <div class="text-[10px] text-gray-400 mb-1">Progress bar color</div>
            <VTextField
              :model-value="(p.progressColor as string) ?? ''"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="#ef4444"
              @update:model-value="v => update('progressColor', v)"
            />
          </div>

          <!-- Auto-cycle -->
          <div class="flex items-center justify-between">
            <span class="text-[11px] text-gray-600">Auto-cycle</span>
            <VSwitch
              :model-value="!!p.cycle"
              density="compact"
              hide-details
              color="primary"
              inset
              @update:model-value="v => update('cycle', v)"
            />
          </div>
          <div v-if="p.cycle">
            <div class="text-[10px] text-gray-400 mb-1">Interval (ms)</div>
            <VTextField
              :model-value="String(p.interval ?? 3000)"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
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
