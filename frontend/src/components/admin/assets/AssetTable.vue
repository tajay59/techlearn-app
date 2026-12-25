<script setup lang="ts">
// The library as a table.
import { computed } from 'vue'
import DataTable from '@/components/admin/DataTable.vue'
import AltTextEdit from '@/components/admin/assets/AltTextEdit.vue'
import StatusDot from '@/components/shared/StatusDot.vue'
import { type Asset, fmtAge, fmtSize } from '@/composables/useAssets'
import { assetState, assetSubline, typeLabel, usedIn } from '@/utils/assetLook'

const props = defineProps<{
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

const all = computed(() => props.assets.every(a => props.selected.has(a.id)))

const columns = [
  { key: 'select', label: 'Select', class: 'pick-cell !pr-0' },
  { key: 'file', label: 'File', class: 'w-full max-w-0' },
  { key: 'type', label: 'Type', wide: true },
  { key: 'state', label: 'Status' },
  { key: 'used', label: 'Used', class: 'max-lg:hidden', wide: true },
  { key: 'size', label: 'Size', class: 'whitespace-nowrap sm:text-right', wide: true },
  { key: 'uploaded', label: 'Uploaded', class: 'sm:text-right', wide: true },
  { key: 'alt', label: 'Alt text', class: 'max-lg:hidden', wide: true },
  { key: 'actions', label: 'Actions', quiet: true },
]
</script>

<template>
  <DataTable label="Files" :columns="columns" :rows="assets" row-key="id">
    <template #head-select>
      <input
        type="checkbox"
        class="size-[18px] accent-brand align-middle"
        :checked="all"
        :aria-label="all ? 'Deselect all' : 'Select all'"
        @change="$emit('toggleAll')"
      />
    </template>
    <template #cell-select="{ row }">
      <input
        type="checkbox"
        class="size-[18px] cursor-pointer accent-brand align-middle"
        :checked="selected.has(row.id)"
        :aria-label="`Select ${row.original_name}`"
        @change="$emit('toggle', row.id)"
      />
    </template>
    <template #cell-file="{ row }">
      <p class="truncate font-medium" :title="row.original_name">{{ row.original_name }}</p>
      <p v-if="assetSubline(row)" class="truncate font-mono text-[12px] text-b-muted">
        {{ assetSubline(row) }}
      </p>
    </template>
    <template #cell-type="{ row }">
      <span class="font-mono text-[12px] text-b-ink2">{{ typeLabel(row) }}</span>
    </template>
    <template #cell-state="{ row }">
      <StatusDot
        v-if="assetState(row)"
        class="lowercase"
        :tone="assetState(row)!.tone"
        :text="assetState(row)!.label"
      />
      <span v-else class="text-b-muted max-sm:hidden">—</span>
    </template>
    <template #cell-used="{ row }">
      <span class="whitespace-nowrap text-[13px] text-b-ink2">
        <span v-if="row.ref_count" class="count" :title="usedIn(row.ref_count)"
          >{{ row.ref_count }}×</span
        >
        {{ row.purpose && row.purpose !== 'general' ? row.purpose : row.ref_count ? '' : '—' }}
      </span>
    </template>
    <template #cell-size="{ row }">
      <span class="count">{{ fmtSize(row.size_bytes) }}</span>
    </template>
    <template #cell-uploaded="{ row }">
      <span class="count">{{ fmtAge(row.uploaded_at) }}</span>
    </template>
    <template #cell-alt="{ row }">
      <div class="w-44">
        <AltTextEdit v-if="row.asset_type === 'image'" :asset="row" :save="saveAlt" />
        <span v-else class="text-b-muted">—</span>
      </div>
    </template>
    <template #cell-actions="{ row }">
      <div class="flex justify-end gap-1 max-sm:-ml-2 max-sm:justify-start">
        <button
          v-if="row.asset_type === 'video' && row.transcode_status === 'failed'"
          type="button"
          class="btn-icon"
          :title="retrying === row.id ? 'Retrying…' : 'Retry transcode'"
          :disabled="retrying === row.id"
          @click="$emit('retry', row)"
        >
          <AppIcon icon="refresh-outline" size="17" />
        </button>
        <button
          type="button"
          class="btn-icon"
          title="View details"
          :aria-label="`View details of ${row.original_name}`"
          @click="$emit('open', row)"
        >
          <AppIcon icon="visibility_outline" size="17" />
        </button>
        <button
          type="button"
          class="btn-icon hover:!text-st-danger"
          title="Delete"
          :aria-label="`Delete ${row.original_name}`"
          @click="$emit('delete', row)"
        >
          <AppIcon icon="delete-outline" size="17" />
        </button>
      </div>
    </template>
  </DataTable>
</template>
