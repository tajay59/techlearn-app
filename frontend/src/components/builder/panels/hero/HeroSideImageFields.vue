<script setup lang="ts">
// The picture beside a hero's text.
import type { HeroProps } from '@/types/blocks/hero'
import PickedMedia from '../parts/PickedMedia.vue'

defineProps<{
  blockId: string
  p: HeroProps
  update: (key: keyof HeroProps, value: unknown) => void
}>()

const COLUMNS = [
  { title: 'Content column', padding: 'contentColPadding', margin: 'contentColMargin' },
  { title: 'Image column', padding: 'sideImagePadding', margin: 'sideImageMargin' },
] as const
const SCALES = ['cover', 'contain', 'auto']
const POSITIONS: Record<string, string> = {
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
  <div class="space-y-4">
    <PickedMedia
      :block-id="blockId"
      :src="p.sideImageAssetId ? `/media/${p.sideImageAssetId}` : ''"
      :current="(p.sideImageAssetId as string) || undefined"
      fit="contain"
      @select="id => update('sideImageAssetId', id)"
      @remove="update('sideImageAssetId', '')"
    />

    <template v-if="p.sideImageAssetId">
      <div class="grid grid-cols-2 gap-3">
        <div role="group" aria-label="Position">
          <div class="insp-label">Position</div>
          <div class="grid grid-cols-2 gap-1">
            <button
              v-for="pos in ['left', 'right'] as const"
              :key="pos"
              type="button"
              class="insp-cell h-9 text-[13px] capitalize"
              :aria-pressed="(p.sideImagePosition ?? 'right') === pos"
              @click="update('sideImagePosition', pos)"
            >
              {{ pos }}
            </button>
          </div>
        </div>
        <div>
          <div class="insp-label">Width</div>
          <VTextField
            :model-value="(p.sideImageSize as string) ?? ''"
            placeholder="45%"
            aria-label="Width"
            @update:model-value="v => update('sideImageSize', v)"
          />
        </div>
      </div>

      <div v-for="column in COLUMNS" :key="column.title" class="insp-part space-y-2">
        <div class="insp-group">{{ column.title }}</div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <div class="insp-label">Padding</div>
            <VTextField
              :model-value="(p[column.padding] as string) ?? '0px'"
              placeholder="0px"
              :aria-label="`${column.title} padding`"
              @update:model-value="v => update(column.padding, v)"
            />
          </div>
          <div>
            <div class="insp-label">Margin</div>
            <VTextField
              :model-value="(p[column.margin] as string) ?? '0px'"
              placeholder="0px"
              :aria-label="`${column.title} margin`"
              @update:model-value="v => update(column.margin, v)"
            />
          </div>
        </div>
      </div>

      <div class="insp-part" role="group" aria-label="Scale">
        <div class="insp-label">Scale</div>
        <div class="grid grid-cols-3 gap-1">
          <button
            v-for="s in SCALES"
            :key="s"
            type="button"
            class="insp-cell h-8 text-[13px] capitalize"
            :aria-pressed="(p.sideImageScale ?? 'cover') === s"
            @click="update('sideImageScale', s)"
          >
            {{ s }}
          </button>
        </div>
        <VTextField
          v-if="!SCALES.includes((p.sideImageScale as string) ?? 'cover')"
          class="mt-2"
          :model-value="(p.sideImageScale as string) ?? ''"
          placeholder="e.g. 80%"
          aria-label="Scale"
          @update:model-value="v => update('sideImageScale', v)"
        />
      </div>

      <div role="group" aria-label="Image position">
        <div class="insp-label">Image Position</div>
        <div class="grid grid-cols-3 gap-1">
          <button
            v-for="(icon, pos) in POSITIONS"
            :key="pos"
            type="button"
            class="insp-cell h-8"
            :aria-pressed="(p.sideImageObjectPosition ?? 'center') === pos"
            :title="pos"
            @click="update('sideImageObjectPosition', pos)"
          >
            <AppIcon :icon="icon" size="18" />
          </button>
        </div>
      </div>
    </template>
  </div>
</template>
