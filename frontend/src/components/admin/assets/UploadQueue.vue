<script setup lang="ts">
// The files being uploaded, in a corner of the page.
import { fmtSize } from '@/composables/useAssets'
import type { QueueRow } from '@/composables/useUploadQueue'

const props = defineProps<{ rows: QueueRow[]; uploading: boolean }>()
defineEmits<{ close: []; clearDone: []; cancel: []; remove: [id: string] }>()

const ICON: Partial<Record<QueueRow['status'], [icon: string, look: string]>> = {
  done: ['check-circle-outline', 'text-st-success'],
  error: ['error-outline', 'text-st-danger'],
  cancelled: ['close-outline', 'text-b-muted'],
}
const busy = (row: QueueRow) => row.status === 'uploading' || row.status === 'transcoding'
const someDone = () => props.rows.some(r => ['done', 'error', 'cancelled'].includes(r.status))
</script>

<template>
  <section
    class="fixed inset-x-4 bottom-4 z-40 flex flex-col overflow-hidden rounded-brand border border-b-border2 bg-b-card shadow-lg sm:left-auto sm:w-88"
    aria-label="Upload queue"
  >
    <div class="flex items-center gap-2 border-b border-b-border py-2 pl-4 pr-2">
      <h2 class="flex-1 text-[14px] font-semibold" aria-live="polite">
        {{ uploading ? 'Uploading…' : 'Upload queue' }}
      </h2>
      <button
        v-if="!uploading && someDone()"
        type="button"
        class="btn btn-sm btn-quiet"
        @click="$emit('clearDone')"
      >
        Clear done
      </button>
      <button type="button" class="btn-icon" aria-label="Close" @click="$emit('close')">
        <AppIcon icon="close-outline" size="17" />
      </button>
    </div>
    <ul class="max-h-72 divide-y divide-b-border overflow-y-auto">
      <li v-for="row in rows" :key="row.id" class="flex items-center gap-3 py-2 pl-4 pr-2">
        <AppIcon
          :icon="ICON[row.status]?.[0] ?? 'upload-file-outline'"
          size="18"
          class="shrink-0"
          :class="ICON[row.status]?.[1] ?? 'text-b-muted'"
        />
        <div class="min-w-0 flex-1">
          <p class="truncate text-[13.5px] font-medium" :title="row.file.name">
            {{ row.file.name }}
          </p>
          <div
            v-if="busy(row)"
            class="mt-1.5 h-1 overflow-hidden rounded-full bg-b-surface2"
            role="progressbar"
            :aria-label="row.file.name"
            :aria-valuenow="row.status === 'uploading' ? row.progress : undefined"
          >
            <div
              class="h-full rounded-full bg-brand"
              :class="row.status === 'transcoding' && 'working'"
              :style="{ width: row.status === 'uploading' ? `${row.progress}%` : '100%' }"
            />
          </div>
          <p v-else-if="row.status === 'error'" class="text-[12.5px] leading-5 text-st-danger">
            {{ row.error }}
          </p>
          <p v-else class="font-mono text-[12px] leading-5 text-b-muted">
            {{ row.status === 'done' ? 'Done · ' : '' }}{{ fmtSize(row.file.size) }}
          </p>
        </div>
        <button
          type="button"
          class="btn-icon"
          :title="busy(row) ? 'Cancel' : 'Remove'"
          :aria-label="`${busy(row) ? 'Cancel' : 'Remove'} ${row.file.name}`"
          @click="busy(row) ? $emit('cancel') : $emit('remove', row.id)"
        >
          <AppIcon icon="close-outline" size="17" />
        </button>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.working {
  animation: working 1.4s ease-in-out infinite;
}
@keyframes working {
  50% {
    opacity: 0.35;
  }
}
@media (prefers-reduced-motion: reduce) {
  .working {
    animation: none;
  }
}
</style>
