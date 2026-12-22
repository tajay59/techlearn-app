<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'
import AddressWarning from './AddressWarning.vue'
import { videoEmbed } from '@/utils/safeUrl'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)

function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')
const assetPickerOpen = ref(false)
const posterPickerOpen = ref(false)

// New blocks from the palette say 'external', which the viewer treats as 'embed'.
const sourceType = computed(() => {
  const s = (p.value.source_type as string) ?? 'embed'
  return s === 'external' ? 'embed' : s
})

// Named only when the viewer will frame it; anything else gets AddressWarning.
const detectedPlatform = computed(() => {
  const player = videoEmbed(p.value.embed_url)
  if (player?.startsWith('https://www.youtube-nocookie.com/'))
    return { label: 'YouTube', color: '#ff0000' }
  if (player?.startsWith('https://player.vimeo.com/')) return { label: 'Vimeo', color: '#1ab7ea' }
  return null
})

const ASPECT_OPTIONS = [
  { value: '16:9', label: '16:9' },
  { value: '4:3', label: '4:3' },
  { value: '9:16', label: '9:16' },
  { value: '1:1', label: '1:1' },
  { value: 'custom', label: 'Free' },
]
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
        <!-- Source type -->
        <div class="px-4 pt-3 pb-2 space-y-2">
          <div class="text-[11px] text-gray-500">Source</div>
          <VBtnToggle
            :model-value="sourceType"
            mandatory
            density="compact"
            variant="outlined"
            divided
            rounded="lg"
            class="w-full"
            @update:model-value="v => update('source_type', v)"
          >
            <VBtn value="embed" class="flex-1 text-xs">Embed URL</VBtn>
            <VBtn value="asset" class="flex-1 text-xs">Asset Library</VBtn>
          </VBtnToggle>

          <!-- Embed URL -->
          <template v-if="sourceType === 'embed'">
            <VTextField
              :model-value="(p.embed_url as string) ?? ''"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="https://www.youtube.com/embed/… or https://player.vimeo.com/…"
              @update:model-value="v => update('embed_url', v)"
            />
            <AddressWarning :value="p.embed_url" kind="video" />
            <div v-if="detectedPlatform" class="flex items-center gap-1.5">
              <span
                class="w-2 h-2 rounded-full shrink-0"
                :style="{ background: detectedPlatform.color }"
              />
              <span class="text-[11px] text-gray-400">{{ detectedPlatform.label }} detected</span>
            </div>
          </template>

          <!-- Asset Library -->
          <template v-else>
            <!-- Video asset -->
            <div class="space-y-1.5">
              <div class="text-[10px] text-gray-400">Video file</div>
              <div
                v-if="p.asset_id"
                class="relative rounded-xl overflow-hidden border border-gray-200 bg-gray-900 flex items-center justify-center"
                style="height: 80px"
              >
                <AppIcon icon="play_circle" class="text-3xl text-gray-500" />
                <span class="text-[10px] text-gray-400 ml-2 font-mono truncate max-w-40">{{
                  p.asset_id
                }}</span>
                <VBtn
                  icon
                  size="x-small"
                  variant="elevated"
                  class="absolute top-1.5 right-1.5 bg-white! text-gray-500"
                  title="Clear"
                  @click="update('asset_id', '')"
                >
                  <AppIcon icon="close" class="text-[14px]" />
                </VBtn>
              </div>
              <VBtn
                variant="outlined"
                size="small"
                class="w-full border-neutral-300 text-gray-600 justify-start"
                @click="assetPickerOpen = true"
              >
                <AppIcon icon="videocam" class="text-[16px] mr-2" />
                {{ p.asset_id ? 'Change video…' : 'Choose from library…' }}
              </VBtn>
              <AssetPickerDialog
                v-model="assetPickerOpen"
                :types="['video']"
                :current-value="(p.asset_id as string) ?? undefined"
                :tutorial-id="builder.tutorialId ?? undefined"
                :block-id="block.id"
                @select="id => update('asset_id', id)"
              />
            </div>

            <!-- Poster image -->
            <div class="space-y-1.5 pt-1">
              <div class="text-[10px] text-gray-400">
                Poster image <span class="text-gray-300">(shown before play)</span>
              </div>
              <div
                v-if="p.posterAssetId"
                class="relative rounded-xl overflow-hidden border border-gray-200 bg-gray-50"
              >
                <img :src="`/media/${p.posterAssetId}`" class="w-full h-20 object-cover" alt="" />
                <VBtn
                  icon
                  size="x-small"
                  variant="elevated"
                  class="absolute top-1.5 right-1.5 bg-white! text-gray-500"
                  title="Clear poster"
                  @click="update('posterAssetId', '')"
                >
                  <AppIcon icon="close" class="text-[14px]" />
                </VBtn>
              </div>
              <VBtn
                variant="outlined"
                size="small"
                class="w-full border-neutral-300 text-gray-600 justify-start"
                @click="posterPickerOpen = true"
              >
                <AppIcon icon="image" class="text-[16px] mr-2" />
                {{ p.posterAssetId ? 'Change poster…' : 'Choose poster image…' }}
              </VBtn>
              <AssetPickerDialog
                v-model="posterPickerOpen"
                :types="['image']"
                :current-value="(p.posterAssetId as string) ?? undefined"
                :tutorial-id="builder.tutorialId ?? undefined"
                :block-id="block.id"
                @select="id => update('posterAssetId', id)"
              />
            </div>
          </template>
        </div>

        <VDivider />

        <!-- Playback -->
        <div class="px-4 pt-3 pb-2 space-y-1">
          <div class="text-[11px] text-gray-500 mb-1">Playback</div>
          <VSwitch
            :model-value="p.controls !== false"
            label="Show controls"
            density="compact"
            hide-details
            color="primary"
            @update:model-value="v => update('controls', v)"
            inset
          />
          <VSwitch
            :model-value="!!p.autoplay"
            label="Autoplay"
            density="compact"
            hide-details
            color="primary"
            @update:model-value="v => update('autoplay', v)"
            inset
          />
          <div v-if="p.autoplay && !p.muted" class="flex items-center gap-1.5 pl-1 py-0.5">
            <AppIcon icon="warning" class="text-[14px] text-amber-500" />
            <span class="text-[10px] text-amber-600"
              >Muted is required for autoplay in most browsers</span
            >
          </div>
          <VSwitch
            :model-value="!!p.loop"
            label="Loop"
            density="compact"
            hide-details
            color="primary"
            @update:model-value="v => update('loop', v)"
            inset
          />
          <VSwitch
            :model-value="!!p.muted"
            label="Muted"
            density="compact"
            hide-details
            color="primary"
            @update:model-value="v => update('muted', v)"
            inset
          />
        </div>

        <VDivider />

        <!-- Display -->
        <div class="px-4 pt-3 pb-2 space-y-2">
          <div class="text-[11px] text-gray-500">Display</div>

          <!-- Aspect ratio -->
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Aspect ratio</div>
            <VBtnToggle
              :model-value="(p.aspectRatio as string) ?? '16:9'"
              mandatory
              density="compact"
              variant="outlined"
              divided
              rounded="lg"
              class="w-full"
              @update:model-value="v => update('aspectRatio', v)"
            >
              <VBtn
                v-for="opt in ASPECT_OPTIONS"
                :key="opt.value"
                :value="opt.value"
                class="flex-1 text-xs"
              >
                {{ opt.label }}
              </VBtn>
            </VBtnToggle>
          </div>

          <!-- Custom height -->
          <div v-if="(p.aspectRatio as string) === 'custom'">
            <div class="text-[10px] text-gray-400 mb-1">Height</div>
            <VTextField
              :model-value="(p.videoHeight as string) ?? ''"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="360px"
              @update:model-value="v => update('videoHeight', v)"
            />
          </div>

          <!-- Video border radius -->
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Video border radius</div>
            <VTextField
              :model-value="(p.videoBorderRadius as string) ?? ''"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="0px"
              @update:model-value="v => update('videoBorderRadius', v)"
            />
          </div>

          <!-- Caption -->
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Caption</div>
            <VTextField
              :model-value="(p.caption as string) ?? ''"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="Video caption (optional)"
              @update:model-value="v => update('caption', v)"
            />
          </div>

          <!-- Credits -->
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Credits</div>
            <VTextField
              :model-value="(p.credits as string) ?? ''"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="© Author / Source"
              @update:model-value="v => update('credits', v)"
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
