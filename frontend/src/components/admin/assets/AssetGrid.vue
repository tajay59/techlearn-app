<script setup lang="ts">
// The library as cards. The picture opens the details.
import AltTextEdit from '@/components/admin/assets/AltTextEdit.vue'
import StatusDot from '@/components/shared/StatusDot.vue'
import { type Asset, fmtAge, mediaUrl } from '@/composables/useAssets'
import { assetState, assetSubline, typeLabel, usedIn } from '@/utils/assetLook'

defineProps<{
  assets: Asset[]
  selected: Set<string>
  retrying: string | null
  saveAlt: (asset: Asset, altText: string) => Promise<unknown>
}>()
defineEmits<{
  toggle: [id: string]
  toggleAll: []
  open: [asset: Asset]
  retry: [asset: Asset]
  delete: [asset: Asset]
}>()

/** An image without a thumbnail shows itself; a video or PDF shows its icon. */
function noThumbnail(e: Event, asset: Asset) {
  const img = e.target as HTMLImageElement
  if (asset.asset_type !== 'image') img.style.display = 'none'
  else if (!img.dataset.whole) {
    img.dataset.whole = 'yes'
    img.src = mediaUrl(asset.id)
  }
}
</script>

<template>
  <div class="grid grid-cols-2 gap-3 sm:grid-cols-3 sm:gap-4 lg:grid-cols-4">
    <div
      v-for="asset in assets"
      :key="asset.id"
      class="panel relative flex min-w-0 flex-col overflow-hidden"
      :class="selected.has(asset.id) && 'outline-2 outline-brand'"
    >
      <div class="relative aspect-[4/3] overflow-hidden border-b border-b-border bg-b-surface2">
        <button
          type="button"
          class="grid size-full place-items-center focus-visible:-outline-offset-2"
          title="View details"
          :aria-label="`View details of ${asset.original_name}`"
          @click="$emit('open', asset)"
        >
          <AppIcon
            v-if="asset.asset_type !== 'image'"
            :icon="asset.asset_type === 'video' ? 'play_circle_outline' : 'article_outline'"
            size="36"
            class="text-b-muted"
          />
          <img
            v-if="asset.asset_type === 'image' || asset.thumbnail_path"
            :src="mediaUrl(asset.id, 'thumbnail')"
            :alt="asset.alt_text || asset.original_name"
            class="absolute inset-0 size-full object-cover"
            loading="lazy"
            @error="noThumbnail($event, asset)"
          />
        </button>
        <span
          class="pointer-events-none absolute bottom-2 left-2 rounded-chip bg-b-card px-1.5 py-0.5 font-mono text-[11px] font-medium text-b-ink2"
          >{{ typeLabel(asset) }}</span
        >
        <span
          v-if="assetState(asset)"
          class="pointer-events-none absolute right-2 top-2 rounded-chip bg-b-card px-2 py-0.5 text-[12px]"
        >
          <StatusDot
            class="lowercase"
            :tone="assetState(asset)!.tone"
            :text="assetState(asset)!.label"
          />
        </span>
        <span
          v-if="asset.transcode_status === 'processing'"
          class="pointer-events-none absolute inset-x-0 bottom-0 bg-b-card px-2 pb-1.5 pt-1"
        >
          <span class="mb-1 flex justify-between font-mono text-[11px] text-b-ink2">
            <span>{{ asset.transcode_codec ?? 'h264' }}</span>
            <span>{{ asset.transcode_progress ?? 0 }}%</span>
          </span>
          <span class="block h-1 overflow-hidden rounded-full bg-b-surface2">
            <span
              class="block h-full bg-brand"
              :style="{ width: `${asset.transcode_progress ?? 0}%` }"
            />
          </span>
        </span>
      </div>

      <label
        class="absolute left-1.5 top-1.5 grid size-8 cursor-pointer place-items-center rounded-chip bg-b-card/90"
      >
        <input
          type="checkbox"
          class="size-[18px] accent-brand"
          :checked="selected.has(asset.id)"
          :aria-label="`Select ${asset.original_name}`"
          @change="$emit('toggle', asset.id)"
        />
      </label>

      <div class="flex min-w-0 flex-1 flex-col px-3 pb-1.5 pt-2.5">
        <p class="truncate text-[13.5px] font-medium" :title="asset.original_name">
          {{ asset.original_name }}
        </p>
        <p class="truncate font-mono text-[12px] leading-5 text-b-muted">
          {{ assetSubline(asset) }}
        </p>
        <AltTextEdit v-if="asset.asset_type === 'image'" :asset="asset" :save="saveAlt" />
        <div class="mt-auto flex items-center gap-2 pt-1 text-[12px] text-b-muted">
          <span class="shrink-0 font-mono">{{ fmtAge(asset.uploaded_at) }}</span>
          <span v-if="asset.ref_count" class="font-mono" :title="usedIn(asset.ref_count)"
            ><span class="sr-only">{{ usedIn(asset.ref_count) }}</span
            ><span aria-hidden="true">{{ asset.ref_count }}×</span></span
          >
          <span
            v-if="asset.purpose && asset.purpose !== 'general'"
            class="truncate max-sm:hidden"
            >{{ asset.purpose }}</span
          >
          <button
            v-if="asset.asset_type === 'video' && asset.transcode_status === 'failed'"
            type="button"
            class="btn-icon ml-auto"
            :title="retrying === asset.id ? 'Retrying…' : 'Retry transcode'"
            :disabled="retrying === asset.id"
            @click="$emit('retry', asset)"
          >
            <AppIcon icon="refresh-outline" size="17" />
          </button>
          <button
            type="button"
            class="btn-icon -mr-1.5 hover:!text-st-danger"
            :class="asset.transcode_status !== 'failed' && 'ml-auto'"
            title="Delete"
            :aria-label="`Delete ${asset.original_name}`"
            @click="$emit('delete', asset)"
          >
            <AppIcon icon="delete-outline" size="17" />
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
