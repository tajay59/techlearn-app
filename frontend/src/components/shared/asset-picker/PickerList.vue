<script setup lang="ts">
// The library as a table, for many files with like pictures.
import { type Asset, fmtAge, fmtSize } from '@/composables/useAssets'
import PickerThumb from './PickerThumb.vue'

defineProps<{
  assets: Asset[]
  chosen: (id: string) => boolean
  current?: string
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
  <table class="data-table w-full">
    <thead>
      <tr>
        <th>Name</th>
        <th class="max-sm:hidden">Size</th>
        <th class="max-sm:hidden">Type</th>
        <th>Uploaded</th>
        <th><span class="sr-only">Delete</span></th>
      </tr>
    </thead>
    <tbody>
      <tr
        v-for="(asset, i) in assets"
        :key="asset.id"
        :class="chosen(asset.id) && 'bg-brand/8'"
        @dblclick="$emit('choose', asset)"
      >
        <td class="w-full max-w-0">
          <button
            type="button"
            data-card
            class="flex w-full min-w-0 cursor-pointer items-center gap-3 text-left"
            :aria-pressed="chosen(asset.id)"
            @click="$emit('open', asset)"
            @focus="$emit('focus', i)"
          >
            <span class="size-9 shrink-0 overflow-hidden rounded-chip bg-b-surface2">
              <PickerThumb :asset="asset" :icon-size="18" />
            </span>
            <span class="truncate text-[13.5px] font-medium" :title="asset.original_name">{{
              asset.original_name
            }}</span>
            <span
              v-if="current === asset.id"
              class="shrink-0 text-[12px] text-b-muted"
              title="Currently in use"
              >In use</span
            >
          </button>
        </td>
        <td class="whitespace-nowrap font-mono text-[12.5px] text-b-muted max-sm:hidden">
          {{ fmtSize(asset.optimized_size_bytes ?? asset.size_bytes) }}
        </td>
        <td class="font-mono text-[12.5px] text-b-muted max-sm:hidden">{{ asset.asset_type }}</td>
        <td class="whitespace-nowrap font-mono text-[12.5px] text-b-muted">
          {{ fmtAge(asset.uploaded_at) }}
        </td>
        <td class="whitespace-nowrap text-right">
          <span v-if="asking === asset.id" class="inline-flex items-center gap-2">
            <span class="text-[13px]">Move to trash?</span>
            <button type="button" class="btn btn-sm" @click="$emit('ask', null)">Cancel</button>
            <button
              type="button"
              class="btn btn-sm btn-danger"
              :disabled="deleting"
              @click="$emit('delete', asset.id)"
            >
              Delete
            </button>
          </span>
          <button
            v-else
            type="button"
            class="btn-icon hover:!text-st-danger"
            title="Delete asset"
            @click="$emit('ask', asset.id)"
          >
            <AppIcon icon="delete_outline" size="17" />
          </button>
        </td>
      </tr>
    </tbody>
  </table>
</template>
