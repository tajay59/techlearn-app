<script setup lang="ts">
// A file as a small picture. A video without a thumbnail shows its first frame.
import { type Asset, mediaUrl } from '@/composables/useAssets'

defineProps<{ asset: Asset; iconSize?: number }>()
</script>

<template>
  <img
    v-if="asset.asset_type === 'image'"
    :src="mediaUrl(asset.id)"
    :alt="asset.alt_text || asset.original_name"
    loading="lazy"
    class="size-full object-cover"
  />
  <img
    v-else-if="asset.asset_type === 'video' && asset.thumbnail_path"
    :src="mediaUrl(asset.id, 'thumbnail')"
    alt=""
    loading="lazy"
    class="size-full object-cover"
  />
  <!-- the icon shows until the video has a frame, or when it has none to give -->
  <span
    v-else-if="asset.asset_type === 'video'"
    class="relative grid size-full place-items-center text-b-muted"
  >
    <AppIcon icon="videocam-outline" :size="iconSize ?? 28" />
    <video
      :src="`${mediaUrl(asset.id)}#t=0.1`"
      preload="metadata"
      muted
      playsinline
      tabindex="-1"
      class="pointer-events-none absolute inset-0 size-full object-cover"
    />
  </span>
  <span v-else class="grid size-full place-items-center text-b-muted">
    <AppIcon icon="picture_as_pdf_outline" :size="iconSize ?? 28" />
  </span>
</template>
