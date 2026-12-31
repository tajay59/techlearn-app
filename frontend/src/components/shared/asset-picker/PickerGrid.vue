<script setup lang="ts">
// The library as cards: a click shows the details, a double click chooses.
import { type Asset, fmtSize } from '@/composables/useAssets'
import { typeLabel } from '@/utils/assetLook'
import PickerThumb from './PickerThumb.vue'

defineProps<{
  assets: Asset[]
  chosen: (id: string) => boolean
  /** The file the block uses now */
  current?: string
  /** The file whose deletion waits for a yes */
  asking: string | null
  deleting: boolean
}>()
defineEmits<{
  open: [asset: Asset]
  choose: [asset: Asset]
  focus: [index: number]
  ask: [id: string | null]
  delete: [id: string]
}>()
</script>

<template>
  <ul class="grid grid-cols-[repeat(auto-fill,minmax(150px,1fr))] gap-3">
    <li
      v-for="(asset, i) in assets"
      :key="asset.id"
      class="group/card relative min-w-0 overflow-hidden rounded-brand border bg-b-card"
      :class="
        chosen(asset.id)
          ? 'border-brand outline-1 outline-brand'
          : 'border-b-border hover:border-b-subtle'
      "
    >
      <button
        type="button"
        data-card
        class="block w-full cursor-pointer text-left focus-visible:-outline-offset-2"
        :aria-pressed="chosen(asset.id)"
        @click="$emit('open', asset)"
        @dblclick="$emit('choose', asset)"
        @focus="$emit('focus', i)"
      >
        <span class="relative block aspect-[4/3] overflow-hidden bg-b-surface2">
          <PickerThumb :asset="asset" />
          <span
            v-if="chosen(asset.id)"
            class="absolute left-2 top-2 grid size-6 place-items-center rounded-chip bg-brand text-brand-on"
          >
            <AppIcon icon="check" size="16" />
          </span>
          <span
            v-else-if="current === asset.id"
            class="absolute left-2 top-2 rounded-chip bg-b-card px-1.5 py-0.5 text-[12px] text-b-ink2"
            title="Currently in use"
            >In use</span
          >
        </span>
        <span class="block px-2.5 pb-2 pt-1.5">
          <span
            class="block truncate text-[13px] font-medium text-b-ink"
            :title="asset.original_name"
            >{{ asset.original_name }}</span
          >
          <span class="block font-mono text-[12px] leading-5 text-b-muted"
            >{{ typeLabel(asset) }} ·
            {{ fmtSize(asset.optimized_size_bytes ?? asset.size_bytes) }}</span
          >
        </span>
      </button>

      <div
        v-if="asking === asset.id"
        class="absolute inset-0 flex flex-col justify-between bg-b-card p-3 text-[13px] leading-5"
        role="group"
        aria-label="Delete asset"
      >
        <p>
          <span class="block font-medium text-b-ink">Move to trash?</span>
          <span class="block text-[12.5px] text-b-muted">An admin can restore it for 7 days</span>
        </p>
        <div class="flex gap-2">
          <button type="button" class="btn btn-sm flex-1" @click="$emit('ask', null)">
            Cancel
          </button>
          <button
            type="button"
            class="btn btn-sm btn-danger flex-1"
            :disabled="deleting"
            @click="$emit('delete', asset.id)"
          >
            Delete
          </button>
        </div>
      </div>
      <button
        v-else
        type="button"
        class="btn-icon absolute right-1.5 top-1.5 bg-b-card opacity-0 focus-visible:opacity-100 group-focus-within/card:opacity-100 group-hover/card:opacity-100 hover:!text-st-danger [@media(hover:none)]:opacity-100"
        title="Delete asset"
        @click="$emit('ask', asset.id)"
      >
        <AppIcon icon="delete_outline" size="17" />
      </button>
    </li>
  </ul>
</template>
