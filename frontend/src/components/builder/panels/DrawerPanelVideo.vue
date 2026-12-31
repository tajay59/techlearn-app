<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'
import AddressWarning from './AddressWarning.vue'
import { videoEmbed } from '@/utils/safeUrl'
import ChoiceBar from './parts/ChoiceBar.vue'
import CaptionsField from './parts/CaptionsField.vue'
import SwitchRow from './parts/SwitchRow.vue'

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

const SOURCE_OPTIONS = [
  { value: 'embed', label: 'Embed URL' },
  { value: 'asset', label: 'Asset Library' },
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
        <!-- Source type -->
        <div class="px-4 pt-3 pb-2 space-y-2">
          <div class="insp-label">Source</div>
          <ChoiceBar
            label="Source"
            :model-value="sourceType"
            :options="SOURCE_OPTIONS"
            @update:model-value="v => update('source_type', v)"
          />

          <!-- Embed URL -->
          <template v-if="sourceType === 'embed'">
            <VTextField
              :model-value="(p.embed_url as string) ?? ''"
              density="compact"
              hide-details
              placeholder="https://www.youtube.com/embed/… or https://player.vimeo.com/…"
              @update:model-value="v => update('embed_url', v)"
            />
            <AddressWarning :value="p.embed_url" kind="video" />
            <div v-if="detectedPlatform" class="flex items-center gap-1.5">
              <span
                class="w-2 h-2 rounded-full shrink-0"
                :style="{ background: detectedPlatform.color }"
              />
              <span class="insp-label">{{ detectedPlatform.label }} detected</span>
            </div>
          </template>

          <!-- Asset Library -->
          <template v-else>
            <!-- Video asset -->
            <div class="space-y-1.5">
              <div class="insp-label">Video file</div>
              <div
                v-if="p.asset_id"
                class="relative rounded-brand overflow-hidden border border-b-border bg-brand flex items-center justify-center"
                style="height: 80px"
              >
                <AppIcon icon="play_circle" class="text-3xl text-b-muted" />
                <span class="text-[12px] text-b-muted ml-2 font-mono truncate max-w-40">{{
                  p.asset_id
                }}</span>
                <button
                  type="button"
                  class="insp-icon insp-remove absolute top-1.5 right-1.5 bg-b-card"
                  title="Clear"
                  aria-label="Clear"
                  @click="update('asset_id', '')"
                >
                  <AppIcon icon="close" size="16" />
                </button>
              </div>
              <button type="button" class="btn btn-sm w-full" @click="assetPickerOpen = true">
                <AppIcon icon="videocam" size="16" />{{
                  p.asset_id ? 'Change video…' : 'Choose from library…'
                }}
              </button>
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
              <div class="insp-label">
                Poster image <span class="text-b-muted">(shown before play)</span>
              </div>
              <div
                v-if="p.posterAssetId"
                class="relative rounded-brand overflow-hidden border border-b-border bg-b-surface"
              >
                <img :src="`/media/${p.posterAssetId}`" class="w-full h-20 object-cover" alt="" />
                <button
                  type="button"
                  class="insp-icon insp-remove absolute top-1.5 right-1.5 bg-b-card"
                  title="Clear poster"
                  aria-label="Clear poster"
                  @click="update('posterAssetId', '')"
                >
                  <AppIcon icon="close" size="16" />
                </button>
              </div>
              <button type="button" class="btn btn-sm w-full" @click="posterPickerOpen = true">
                <AppIcon icon="image" size="16" />{{
                  p.posterAssetId ? 'Change poster…' : 'Choose poster image…'
                }}
              </button>
              <AssetPickerDialog
                v-model="posterPickerOpen"
                :types="['image']"
                :current-value="(p.posterAssetId as string) ?? undefined"
                :tutorial-id="builder.tutorialId ?? undefined"
                :block-id="block.id"
                @select="id => update('posterAssetId', id)"
              />
            </div>

            <CaptionsField
              :captions="p.captions"
              :language="p.captionsLanguage"
              @captions="v => update('captions', v)"
              @language="v => update('captionsLanguage', v)"
            />
          </template>
        </div>

        <VDivider />

        <!-- Playback -->
        <div class="px-4 pt-3 pb-2 space-y-1">
          <div class="insp-group">Playback</div>
          <SwitchRow
            label="Show controls"
            :on="p.controls !== false"
            @change="v => update('controls', v)"
          />
          <SwitchRow label="Autoplay" :on="!!p.autoplay" @change="v => update('autoplay', v)" />
          <div v-if="p.autoplay && !p.muted" class="flex items-center gap-1.5 pl-1 py-0.5">
            <AppIcon icon="warning" class="text-[14px] text-st-warning" />
            <span class="text-[12px] text-st-warning"
              >Muted is required for autoplay in most browsers</span
            >
          </div>
          <SwitchRow label="Loop" :on="!!p.loop" @change="v => update('loop', v)" />
          <SwitchRow label="Muted" :on="!!p.muted" @change="v => update('muted', v)" />
        </div>

        <VDivider />

        <!-- Display -->
        <div class="px-4 pt-3 pb-2 space-y-2">
          <div class="insp-group">Display</div>

          <!-- Aspect ratio -->
          <div>
            <div class="insp-label">Aspect ratio</div>
            <ChoiceBar
              label="Aspect ratio"
              :model-value="(p.aspectRatio as string) ?? '16:9'"
              :options="ASPECT_OPTIONS"
              @update:model-value="v => update('aspectRatio', v)"
            />
          </div>

          <!-- Custom height -->
          <div v-if="(p.aspectRatio as string) === 'custom'">
            <div class="insp-label">Height</div>
            <VTextField
              aria-label="Height"
              :model-value="(p.videoHeight as string) ?? ''"
              density="compact"
              hide-details
              placeholder="360px"
              @update:model-value="v => update('videoHeight', v)"
            />
          </div>

          <!-- Video border radius -->
          <div>
            <div class="insp-label">Video border radius</div>
            <VTextField
              aria-label="Video border radius"
              :model-value="(p.videoBorderRadius as string) ?? ''"
              density="compact"
              hide-details
              placeholder="0px"
              @update:model-value="v => update('videoBorderRadius', v)"
            />
          </div>

          <!-- Caption -->
          <div>
            <div class="insp-label">Caption</div>
            <VTextField
              aria-label="Caption"
              :model-value="(p.caption as string) ?? ''"
              density="compact"
              hide-details
              placeholder="Video caption (optional)"
              @update:model-value="v => update('caption', v)"
            />
          </div>

          <!-- Credits -->
          <div>
            <div class="insp-label">Credits</div>
            <VTextField
              aria-label="Credits"
              :model-value="(p.credits as string) ?? ''"
              density="compact"
              hide-details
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
