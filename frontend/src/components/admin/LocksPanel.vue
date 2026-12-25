<script setup lang="ts">
// Who has a tutorial open in the builder, and a way to take the lock from them.
import { onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import api from '@/composables/useApi'
import { useToast } from '@/composables/useToast'
import { apiErrorMessage } from '@/utils/apiError'
import DataTable from '@/components/admin/DataTable.vue'

interface LockEntry {
  tutorial_id: string
  locked_by_id: string
  locked_by_name: string
  since: string
}

/** How many there are, for the page's own label. */
const count = defineModel<number>('count')

const toast = useToast()
const locks = ref<LockEntry[]>([])
const loading = ref(true)
const releasing = ref<string | null>(null)

const columns = [
  { key: 'tutorial', label: 'Tutorial ID' },
  { key: 'who', label: 'Locked by' },
  { key: 'since', label: 'Since' },
  { key: 'expires', label: 'Expires', wide: true },
  { key: 'release', label: 'Actions', quiet: true, class: 'sm:text-right' },
]

watch(locks, now => (count.value = now.length))

async function fetchLocks() {
  loading.value = true
  try {
    const res = await api.get<LockEntry[]>('/tutorials/admin/locks')
    locks.value = Array.isArray(res.data) ? res.data : []
  } catch {
    toast.add({ severity: 'error', summary: 'Could not load locks', life: 3500 })
  } finally {
    loading.value = false
  }
}

async function forceRelease(tutorialId: string) {
  releasing.value = tutorialId
  try {
    await api.delete(`/tutorials/admin/locks/${tutorialId}`)
    await fetchLocks()
    toast.add({ severity: 'success', summary: 'Lock released', life: 3500 })
  } catch (err) {
    toast.add({
      severity: 'error',
      summary: apiErrorMessage(err) ?? 'Release failed',
      life: 3500,
    })
  } finally {
    releasing.value = null
  }
}

const time = (at: number | string, day = false) =>
  new Date(at).toLocaleString('en-GB', {
    hour: '2-digit',
    minute: '2-digit',
    ...(day && { day: 'numeric', month: 'short' }),
  })
const expires = (since: string) => new Date(since).getTime() + 30 * 60 * 1000

onMounted(fetchLocks)
</script>

<template>
  <div>
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <p class="max-w-[62ch] text-[13.5px] leading-5 text-b-muted">
        Active builder locks. Force-releasing a lock lets another user open the tutorial for
        editing.
      </p>
      <button type="button" class="btn btn-sm" :disabled="loading" @click="fetchLocks">
        <AppIcon icon="refresh-outline" size="15" /> Refresh
      </button>
    </div>
    <DataTable
      label="Active builder locks"
      :columns="columns"
      :rows="locks"
      row-key="tutorial_id"
      :loading="loading"
    >
      <template #empty>No active locks — all tutorials are free to edit.</template>
      <template #cell-tutorial="{ row }">
        <RouterLink
          :to="`/builder/${row.tutorial_id}`"
          class="link font-mono text-[12px] break-all"
        >
          {{ row.tutorial_id }}
        </RouterLink>
      </template>
      <template #cell-who="{ row }">
        <p class="font-medium">{{ row.locked_by_name }}</p>
        <p class="font-mono text-[12px] text-b-muted break-all max-sm:hidden">
          {{ row.locked_by_id }}
        </p>
      </template>
      <template #cell-since="{ row }">
        <span class="font-mono text-[12px] text-b-muted">{{ time(row.since, true) }}</span>
      </template>
      <template #cell-expires="{ row }">
        <span class="font-mono text-[12px] text-b-muted">{{ time(expires(row.since)) }}</span>
      </template>
      <template #cell-release="{ row }">
        <button
          type="button"
          class="btn btn-sm btn-danger max-sm:mt-1.5"
          :disabled="releasing === row.tutorial_id"
          @click="forceRelease(row.tutorial_id)"
        >
          <AppIcon icon="lock-open-right-outline" size="15" />
          Force release
        </button>
      </template>
    </DataTable>
  </div>
</template>
