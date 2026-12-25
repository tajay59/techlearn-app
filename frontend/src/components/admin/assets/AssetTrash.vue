<script setup lang="ts">
// What was deleted in the last seven days, and can still come back.
import { computed } from 'vue'
import DataTable from '@/components/admin/DataTable.vue'
import { type Asset, fmtAge, fmtSize } from '@/composables/useAssets'
import { typeLabel } from '@/utils/assetLook'

const props = defineProps<{ assets: Asset[]; selected: Set<string>; restoring: string | null }>()
defineEmits<{
  toggle: [id: string]
  toggleAll: []
  restore: [asset: Asset]
  delete: [asset: Asset]
}>()

const all = computed(() => props.selected.size === props.assets.length)
const deletedAt = (asset: Asset) => (asset as Asset & { deleted_at: string }).deleted_at

const columns = [
  { key: 'select', label: 'Select', class: '!pr-0' },
  { key: 'file', label: 'File', class: 'w-full max-w-0' },
  { key: 'type', label: 'Type', wide: true },
  { key: 'deleted', label: 'Deleted', class: 'sm:text-right' },
  { key: 'actions', label: 'Actions', quiet: true },
]
</script>

<template>
  <div>
    <p v-if="assets.length" class="mb-3 text-[13.5px] text-b-muted">
      Assets in trash are automatically purged after 7 days.
    </p>
    <DataTable label="Trash" :columns="columns" :rows="assets" row-key="id">
      <template #empty>Trash is empty.</template>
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
        <p class="font-mono text-[12px] text-b-muted">{{ fmtSize(row.size_bytes) }}</p>
      </template>
      <template #cell-type="{ row }">
        <span class="font-mono text-[12px] text-b-ink2">{{ typeLabel(row) }}</span>
      </template>
      <template #cell-deleted="{ row }">
        <span class="count">{{ fmtAge(deletedAt(row)) }}</span>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex items-center gap-1 sm:justify-end">
          <button
            type="button"
            class="btn btn-sm"
            :disabled="restoring === row.id"
            @click="$emit('restore', row)"
          >
            <AppIcon icon="restore-from-trash-outline" size="16" /> Restore
          </button>
          <button
            type="button"
            class="btn-icon hover:!text-st-danger"
            title="Permanently delete"
            :aria-label="`Permanently delete ${row.original_name}`"
            @click="$emit('delete', row)"
          >
            <AppIcon icon="delete-forever-outline" size="18" />
          </button>
        </div>
      </template>
    </DataTable>
  </div>
</template>
