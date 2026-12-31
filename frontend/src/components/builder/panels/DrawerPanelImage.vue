<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'
import AddressWarning from './AddressWarning.vue'
import ChoiceBar from './parts/ChoiceBar.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)

function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')
const assetPickerOpen = ref(false)

const hasSource = computed(() => !!(p.value.asset_id || p.value.src))

function clearSource() {
  update('asset_id', '')
  update('src', '')
}

const FIT_OPTIONS = [
  { value: 'contain', label: 'Contain' },
  { value: 'cover', label: 'Cover' },
  { value: 'fill', label: 'Fill' },
  { value: 'none', label: 'None' },
]

const ALIGNMENT_OPTIONS = [
  { value: 'left', label: 'Left', icon: 'format_align_left' },
  { value: 'center', label: 'Centre', icon: 'format_align_center' },
  { value: 'right', label: 'Right', icon: 'format_align_right' },
]

// ── Padding / Margin link state ────────────────────────────────────────────

const POS_ICONS: Record<string, string> = {
  'left top': 'north_west',
  'center top': 'north',
  'right top': 'north_east',
  'left center': 'west',
  center: 'circle',
  'right center': 'east',
  'left bottom': 'south_west',
  'center bottom': 'south',
  'right bottom': 'south_east',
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
        <!-- Image source -->
        <div class="px-4 pt-3 pb-2 space-y-2">
          <div class="insp-label">Image source</div>

          <!-- Thumbnail preview -->
          <div
            v-if="p.asset_id"
            class="relative rounded-brand overflow-hidden border border-b-border bg-b-surface"
          >
            <img :src="`/media/${p.asset_id}`" class="w-full h-28 object-cover" alt="" />
            <button
              type="button"
              class="insp-icon insp-remove absolute top-1.5 right-1.5 bg-b-card"
              title="Clear image"
              aria-label="Clear image"
              @click="clearSource"
            >
              <AppIcon icon="close" size="16" />
            </button>
          </div>

          <button type="button" class="btn btn-sm w-full" @click="assetPickerOpen = true">
            <AppIcon icon="image" size="16" />{{
              p.asset_id ? 'Change image…' : 'Choose from library…'
            }}
          </button>

          <AssetPickerDialog
            v-model="assetPickerOpen"
            :types="['image']"
            :current-value="(p.asset_id as string) ?? undefined"
            :tutorial-id="builder.tutorialId ?? undefined"
            :block-id="block.id"
            @select="
              (id, alt) => {
                // The library's words, unless this picture has its own
                if (alt && (!p.alt || id !== p.asset_id)) update('alt', alt)
                update('asset_id', id)
                update('src', '')
              }
            "
          />

          <!-- External URL -->
          <div>
            <div class="insp-label">Or external URL</div>
            <VTextField
              aria-label="Or external URL"
              :model-value="(p.src as string) ?? ''"
              density="compact"
              hide-details
              placeholder="https://example.com/image.jpg"
              @update:model-value="
                v => {
                  update('src', v)
                  if (v) update('asset_id', '')
                }
              "
            />
          </div>

          <button
            type="button"
            class="insp-action"
            v-if="hasSource && !p.asset_id"
            @click="clearSource"
          >
            Clear source
          </button>
        </div>

        <VDivider />

        <!-- Alt + Caption -->
        <div class="px-4 pt-3 pb-2 space-y-2">
          <div>
            <div class="insp-label">Alt text</div>
            <VTextField
              aria-label="Alt text"
              :model-value="(p.alt as string) ?? ''"
              density="compact"
              hide-details
              placeholder="Describe the image"
              @update:model-value="v => update('alt', v)"
            />
            <p v-if="hasSource && !p.alt" class="mt-1 text-[12px] leading-snug text-b-muted">
              Left empty, screen readers skip the picture. That is right only for decoration.
            </p>
          </div>
          <div>
            <div class="insp-label">Caption</div>
            <VTextField
              aria-label="Caption"
              :model-value="(p.caption as string) ?? ''"
              density="compact"
              hide-details
              placeholder="Image caption (optional)"
              @update:model-value="v => update('caption', v)"
            />
          </div>
          <div>
            <div class="insp-label">Credits</div>
            <VTextField
              aria-label="Credits"
              :model-value="(p.credits as string) ?? ''"
              density="compact"
              hide-details
              placeholder="© Photographer / Source"
              @update:model-value="v => update('credits', v)"
            />
          </div>
        </div>

        <VDivider />

        <!-- Link -->
        <div class="px-4 pt-3 pb-2">
          <div class="insp-label">
            Link URL <span class="text-b-muted">(makes image clickable)</span>
          </div>
          <VTextField
            aria-label="Link URL"
            :model-value="(p.href as string) ?? ''"
            density="compact"
            hide-details
            placeholder="https://"
            @update:model-value="v => update('href', v)"
          />
          <AddressWarning :value="p.href" kind="link" />
        </div>

        <VDivider />

        <!-- Dimensions -->
        <div class="px-4 pt-3 pb-2">
          <div class="insp-group">Dimensions</div>
          <div class="grid grid-cols-2 gap-2">
            <div>
              <div class="insp-label">Width</div>
              <VTextField
                aria-label="Width"
                :model-value="(p.width as string) ?? ''"
                density="compact"
                hide-details
                placeholder="100%"
                @update:model-value="v => update('width', v)"
              />
            </div>
            <div>
              <div class="insp-label">Height</div>
              <VTextField
                aria-label="Height"
                :model-value="(p.height as string) ?? ''"
                density="compact"
                hide-details
                placeholder="auto"
                @update:model-value="v => update('height', v)"
              />
            </div>
          </div>
        </div>

        <VDivider />

        <!-- Object fit -->
        <div class="px-4 pt-3 pb-2">
          <div class="insp-label">Object fit</div>
          <ChoiceBar
            label="Object fit"
            :model-value="p.fit ?? 'contain'"
            :options="FIT_OPTIONS"
            @update:model-value="v => update('fit', v)"
          />
        </div>

        <VDivider />

        <!-- Alignment -->
        <div class="px-4 pt-3 pb-2">
          <div class="insp-label">Alignment</div>
          <ChoiceBar
            label="Alignment"
            :model-value="p.alignment ?? 'left'"
            :options="ALIGNMENT_OPTIONS"
            icons-only
            @update:model-value="v => update('alignment', v)"
          />
        </div>

        <VDivider />

        <!-- Image border radius -->
        <div class="px-4 pt-3 pb-2">
          <div class="insp-label">Image border radius</div>
          <VTextField
            aria-label="Image border radius"
            :model-value="(p.imageBorderRadius as string) ?? ''"
            density="compact"
            hide-details
            placeholder="0px"
            @update:model-value="v => update('imageBorderRadius', v)"
          />
        </div>

        <VDivider />

        <!-- Image position -->
        <div class="px-4 pt-3 pb-2">
          <div class="insp-label">Image position</div>
          <div class="grid grid-cols-3 gap-1">
            <button
              v-for="pos in [
                'left top',
                'center top',
                'right top',
                'left center',
                'center',
                'right center',
                'left bottom',
                'center bottom',
                'right bottom',
              ]"
              :key="pos"
              class="flex items-center justify-center p-1.5 rounded-brand border transition-colors"
              :class="
                ((p.imageObjectPosition as string) ?? 'center') === pos
                  ? 'border-brand bg-brand/8 text-brand'
                  : 'border-b-border text-b-muted hover:bg-b-surface hover:text-b-muted'
              "
              :title="pos"
              @click="update('imageObjectPosition', pos)"
            >
              <AppIcon :icon="POS_ICONS[pos]" size="18" />
            </button>
          </div>
        </div>

        <VDivider />

        <!-- Opacity -->
        <div class="px-4 pt-3 pb-3">
          <div class="insp-label">
            Opacity <span class="text-b-muted ml-1">{{ (p.opacity as number) ?? 100 }}%</span>
          </div>
          <VSlider
            aria-label="Opacity"
            :model-value="(p.opacity as number) ?? 100"
            :min="0"
            :max="100"
            :step="1"
            density="compact"
            hide-details
            color="primary"
            @update:model-value="v => update('opacity', v)"
          />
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
