<script setup lang="ts">
// The learning paths: a list, and a dialog to add or change one.
import { onMounted, ref } from 'vue'
import { useAuthStore } from '@/stores/auth'
import api from '@/composables/useApi'
import { useConfirm } from '@/composables/useConfirm'
import { useToast } from '@/composables/useToast'
import type { Track } from '@/types/tutorial'
import { apiErrorMessage } from '@/utils/apiError'
import AdminDialog from '@/components/admin/AdminDialog.vue'
import DataTable from '@/components/admin/DataTable.vue'

const tracks = defineModel<Track[]>({ required: true })

const auth = useAuthStore()
const toast = useToast()
const confirm = useConfirm()

function showToast(msg: string, type: 'ok' | 'err') {
  toast.add({ severity: type === 'ok' ? 'success' : 'error', summary: msg, life: 3500 })
}

const tracksLoading = ref(false)
const trackDialog = ref(false)
const trackSaving = ref(false)
const trackForm = ref({ name: '', slug: '', color: '#1f8a5b', description: '', order: 0 })
const editingTrackId = ref<string | null>(null)

function openNewTrack() {
  editingTrackId.value = null
  trackForm.value = {
    name: '',
    slug: '',
    color: '#1f8a5b',
    description: '',
    order: tracks.value.length + 1,
  }
  trackDialog.value = true
}

function openEditTrack(t: Track) {
  editingTrackId.value = t.id
  trackForm.value = {
    name: t.name,
    slug: t.slug,
    color: t.color,
    description: t.description,
    order: t.order,
  }
  trackDialog.value = true
}

function autoSlug() {
  if (!editingTrackId.value) {
    trackForm.value.slug = trackForm.value.name
      .toLowerCase()
      .trim()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/(^-|-$)/g, '')
  }
}

async function fetchTracks() {
  tracksLoading.value = true
  try {
    const res = await api.get<Track[]>('/tracks')
    tracks.value = res.data
  } catch {
    showToast('Could not load tracks', 'err')
  } finally {
    tracksLoading.value = false
  }
}

async function saveTrack() {
  trackSaving.value = true
  try {
    if (editingTrackId.value) {
      await api.put(`/tracks/${editingTrackId.value}`, trackForm.value)
    } else {
      await api.post('/tracks', trackForm.value)
    }
    trackDialog.value = false
    await fetchTracks()
    showToast(editingTrackId.value ? 'Track updated' : 'Track created', 'ok')
  } catch (err: any) {
    showToast(apiErrorMessage(err) ?? 'Save failed', 'err')
  } finally {
    trackSaving.value = false
  }
}

async function deleteTrack(id: string) {
  const yes = await confirm({
    title: 'Delete track?',
    message:
      'Removing this track will not delete its tutorials, but they will no longer appear under this learning path on the homepage. This cannot be undone.',
    accept: 'Delete track',
    danger: true,
  })
  if (!yes) return
  try {
    await api.delete(`/tracks/${id}`)
    await fetchTracks()
    showToast('Track deleted', 'ok')
  } catch (err: any) {
    showToast(apiErrorMessage(err) ?? 'Delete failed', 'err')
  }
}

const columns = [
  { key: 'name', label: 'Name', class: 'whitespace-nowrap' },
  { key: 'slug', label: 'Slug' },
  { key: 'description', label: 'Description', class: 'w-full max-w-0', wide: true },
  { key: 'tutorials', label: 'Tutorials', class: 'sm:text-right' },
  { key: 'actions', label: 'Actions', quiet: true },
]

onMounted(fetchTracks)
defineExpose({ create: openNewTrack })
</script>

<template>
  <div>
    <DataTable
      label="Tracks"
      :columns="columns"
      :rows="tracks"
      row-key="id"
      :loading="tracksLoading"
    >
      <template #empty>
        <p>No tracks yet. Tracks organise tutorials into learning paths.</p>
        <button
          v-if="auth.role === 'admin' || auth.role === 'editor'"
          type="button"
          class="btn mt-4"
          @click="openNewTrack"
        >
          <AppIcon icon="add-outline" size="17" /> Create first track
        </button>
      </template>
      <template #cell-name="{ row }">
        <span class="inline-flex items-center gap-2.5 font-medium">
          <!-- The track's own colour -->
          <span
            class="size-3 shrink-0 rounded-chip border border-b-border2"
            :style="{ background: row.color }"
          />{{ row.name }}
        </span>
      </template>
      <template #cell-slug="{ row }">
        <code class="font-mono text-[12px] text-b-muted">{{ row.slug }}</code>
      </template>
      <template #cell-description="{ row }">
        <p class="truncate text-b-ink2">{{ row.description || '—' }}</p>
      </template>
      <template #cell-tutorials="{ row }">
        <span class="count">{{ row.tutorial_count }}</span><span
          class="text-[13px] text-b-muted sm:hidden"
        >
          tutorials</span
        >
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end gap-1 max-sm:-ml-2 max-sm:justify-start">
          <button
            v-if="auth.role === 'admin' || auth.role === 'editor'"
            type="button"
            class="btn-icon"
            title="Edit track"
            aria-label="Edit track"
            @click="openEditTrack(row)"
          >
            <AppIcon icon="edit-outline" size="17" />
          </button>
          <button
            v-if="auth.role === 'admin'"
            type="button"
            class="btn-icon hover:!text-st-danger"
            title="Delete track"
            aria-label="Delete track"
            @click="deleteTrack(row.id)"
          >
            <AppIcon icon="delete-outline" size="17" />
          </button>
        </div>
      </template>
    </DataTable>

    <AdminDialog v-model="trackDialog" :title="editingTrackId ? 'Edit track' : 'New track'">
      <form id="track" class="space-y-4" @submit.prevent="saveTrack">
        <div>
          <label class="field-label" for="track-name">Name</label>
          <input
            id="track-name"
            v-model="trackForm.name"
            type="text"
            placeholder="e.g. Vue"
            class="field"
            @input="autoSlug"
          />
        </div>
        <div>
          <label class="field-label" for="track-slug">Slug</label>
          <input
            id="track-slug"
            v-model="trackForm.slug"
            type="text"
            placeholder="e.g. vue"
            class="field font-mono"
            aria-describedby="track-slug-note"
          />
          <p id="track-slug-note" class="mt-1.5 text-[12.5px] text-b-muted">
            Unique identifier used in URLs. Auto-generated from name on create.
          </p>
        </div>
        <div class="flex gap-4">
          <div class="flex-1">
            <label class="field-label" for="track-colour">Colour</label>
            <div class="flex items-center gap-2">
              <input
                v-model="trackForm.color"
                type="color"
                aria-label="Pick a colour"
                class="field !w-11 shrink-0 cursor-pointer !p-1"
              />
              <input
                id="track-colour"
                v-model="trackForm.color"
                type="text"
                placeholder="#1f8a5b"
                class="field font-mono"
              />
            </div>
          </div>
          <div class="w-24">
            <label class="field-label" for="track-order">Order</label>
            <input
              id="track-order"
              v-model.number="trackForm.order"
              type="number"
              min="0"
              class="field"
            />
          </div>
        </div>
        <div>
          <label class="field-label" for="track-description">Description</label>
          <textarea
            id="track-description"
            v-model="trackForm.description"
            rows="3"
            placeholder="Short description shown on the homepage tracks grid…"
            class="field resize-none"
          />
        </div>
      </form>
      <template #actions>
        <button type="button" class="btn" @click="trackDialog = false">Cancel</button>
        <button
          type="submit"
          form="track"
          class="btn btn-primary"
          :disabled="trackSaving || !trackForm.name.trim() || !trackForm.slug.trim()"
        >
          {{ trackSaving ? 'Saving…' : editingTrackId ? 'Save changes' : 'Create track' }}
        </button>
      </template>
    </AdminDialog>
  </div>
</template>
