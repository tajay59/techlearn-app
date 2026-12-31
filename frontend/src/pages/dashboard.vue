<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["author", "editor", "admin"] } }
</route>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useTutorialStore } from '@/stores/tutorial'
import api from '@/composables/useApi'
import { allPages } from '@/utils/paging'
import { apiErrorMessage } from '@/utils/apiError'
import { useConfirm } from '@/composables/useConfirm'
import { useFocusReturn } from '@/composables/useFocusReturn'
import { useToast } from '@/composables/useToast'
import SiteNav from '@/components/SiteNav.vue'
import StatusChip from '@/components/shared/StatusChip.vue'
import type { Track, Tutorial } from '@/types/tutorial'
import type { SeriesSummary } from '@/types/series'

const router = useRouter()
const auth = useAuthStore()
const tutorialStore = useTutorialStore()

const toast = useToast()
const confirm = useConfirm()

// ── New tutorial dialog ──────────────────────────────────────────────────────
const showNew = ref(false)
useFocusReturn(showNew)
const titleField = ref<HTMLInputElement | null>(null)
const newTitle = ref('')
const newDesc = ref('')
const newCategory = ref('')
const creating = ref(false)
const tracks = ref<Track[]>([])

async function openNew() {
  showNew.value = true
  try {
    tracks.value = (await api.get<Track[]>('/tracks')).data
  } catch {
    /* the track can be set later, in the builder's Details */
  }
}

// ── Workflow action ──────────────────────────────────────────────────────────
const actioning = ref<string | null>(null)

// ── Series ───────────────────────────────────────────────────────────────────
const seriesList = ref<SeriesSummary[] | null>(null)
const seriesError = ref(false)
async function fetchSeries() {
  try {
    seriesList.value = await allPages<SeriesSummary>('/series')
  } catch {
    seriesError.value = true
  }
}

onMounted(() => {
  tutorialStore.fetchMine()
  fetchSeries()
})

async function createTutorial() {
  if (!newTitle.value.trim()) return
  creating.value = true
  try {
    const t = await tutorialStore.create({
      title: newTitle.value.trim(),
      description: newDesc.value.trim(),
      category: newCategory.value || undefined,
    })
    toast.add({ severity: 'success', summary: `Created: ${t.title}`, life: 3000 })
    showNew.value = false
    newTitle.value = ''
    newDesc.value = ''
    newCategory.value = ''
    router.push(`/builder/${t.id}`)
  } catch (err) {
    toast.add({ severity: 'error', summary: apiErrorMessage(err) ?? 'Create failed' })
  } finally {
    creating.value = false
  }
}

async function deleteTutorial(t: Tutorial) {
  const yes = await confirm({
    title: 'Delete tutorial?',
    message:
      'The tutorial goes for good, with all its versions, readers’ progress and the notifications about it.',
    accept: 'Delete',
    danger: true,
  })
  if (!yes) return
  try {
    await tutorialStore.remove(t.id)
    toast.add({ severity: 'success', summary: 'Deleted', detail: t.title, life: 3000 })
  } catch {
    toast.add({ severity: 'error', summary: 'Delete failed' })
  }
}

async function doTransition(id: string, action: string, label: string) {
  actioning.value = id + action
  try {
    const status = await tutorialStore.transition(id, action)
    toast.add({
      severity: 'success',
      summary: `${label} — ${status.replace('_', ' ')}`,
      life: 3000,
    })
  } catch (err: any) {
    toast.add({ severity: 'error', summary: `Action failed: ${apiErrorMessage(err) ?? ''}` })
  } finally {
    actioning.value = null
  }
}

function formatDate(iso?: string | null) {
  if (!iso) return '—'
  return new Date(iso).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}
</script>

<template>
  <div class="min-h-screen bg-b-surface font-sans text-b-ink">
    <SiteNav />

    <header class="border-b border-b-border bg-b-card">
      <div
        class="mx-auto flex max-w-content flex-wrap items-center justify-between gap-x-6 gap-y-4 px-4 py-6 sm:px-5 md:px-7 md:py-8"
      >
        <h1 class="display text-[24px] font-semibold leading-[1.2] sm:text-[28px]">Dashboard</h1>
        <div class="flex items-center gap-2">
          <RouterLink to="/profile" class="btn btn-quiet">Profile</RouterLink>
          <button type="button" class="btn btn-primary" @click="openNew()">
            <AppIcon icon="add" size="16" />New Tutorial
          </button>
        </div>
      </div>
    </header>

    <div class="mx-auto max-w-content px-4 pt-8 pb-16 sm:px-5 md:px-7">
      <!-- Tutorials: what most people come here for -->
      <section aria-labelledby="dash-tutorials-heading">
        <h2 id="dash-tutorials-heading" class="display mb-3 text-[20px] font-semibold">
          Tutorials
        </h2>

        <div
          v-if="tutorialStore.loading"
          class="divide-y divide-b-border rounded-brand border border-b-border bg-b-card"
          aria-hidden="true"
        >
          <div v-for="n in 4" :key="n" class="flex items-center gap-4 px-4 py-4">
            <div class="skeleton h-[22px] w-20 animate-pulse" />
            <div class="skeleton h-4 w-2/5 animate-pulse" />
          </div>
        </div>

        <div
          v-else-if="tutorialStore.tutorials.length === 0"
          class="rounded-brand border border-b-border bg-b-card px-5 py-8"
        >
          <p class="text-[14px] font-semibold">No tutorials yet</p>
          <p class="mt-1 text-[14px] text-b-muted">Create your first tutorial to get started.</p>
          <button type="button" class="btn mt-5" @click="openNew()">Create Tutorial</button>
        </div>

        <div v-else class="divide-y divide-b-border rounded-brand border border-b-border bg-b-card">
          <!-- On a phone the actions get a line of their own -->
          <div
            v-for="t in tutorialStore.tutorials"
            :key="t.id"
            class="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 md:flex-nowrap"
          >
            <div class="shrink-0 md:w-[92px]"><StatusChip :status="t.status" /></div>
            <div class="min-w-0 max-md:order-first max-md:basis-full md:flex-1">
              <p class="text-[14px] font-semibold leading-snug md:truncate">{{ t.title }}</p>
              <p class="mt-1 font-mono text-[12px] text-b-muted">
                <template v-if="t.category">{{ t.category }} · </template>updated
                {{ formatDate(t.updated_at) }}
              </p>
            </div>

            <div class="ml-auto flex flex-wrap items-center justify-end gap-1.5">
              <!-- Submit for review (author, draft) -->
              <button
                v-if="auth.hasRole('author', 'editor', 'admin') && t.status === 'draft'"
                type="button"
                class="btn btn-sm"
                :disabled="actioning === t.id + 'submit'"
                @click="doTransition(t.id, 'submit', 'Submitted for review')"
              >
                Submit
              </button>

              <!-- Take it back before anyone approves it (its author, in_review) -->
              <button
                v-if="t.status === 'in_review' && t.author_id === auth.user?.id"
                type="button"
                class="btn btn-sm"
                :disabled="actioning === t.id + 'withdraw'"
                @click="doTransition(t.id, 'withdraw', 'Taken back')"
              >
                Take back
              </button>

              <!-- Request changes (editor/admin, in_review or approved) -->
              <button
                v-if="
                  auth.hasRole('editor', 'admin') &&
                  (t.status === 'in_review' || t.status === 'approved')
                "
                type="button"
                class="btn btn-sm"
                :disabled="actioning === t.id + 'request-changes'"
                @click="doTransition(t.id, 'request-changes', 'Changes requested')"
              >
                Request Changes
              </button>

              <!-- Approve (editor/admin, in_review) -->
              <button
                v-if="auth.hasRole('editor', 'admin') && t.status === 'in_review'"
                type="button"
                class="btn btn-sm"
                :disabled="actioning === t.id + 'approve'"
                @click="doTransition(t.id, 'approve', 'Approved')"
              >
                Approve
              </button>

              <!-- Publish (admin, approved) -->
              <button
                v-if="auth.hasRole('admin') && t.status === 'approved'"
                type="button"
                class="btn btn-sm"
                :disabled="actioning === t.id + 'publish'"
                @click="doTransition(t.id, 'publish', 'Published')"
              >
                Publish
              </button>

              <!-- Review the pinned version (editor/admin; ADR-0009): the step before the others -->
              <RouterLink
                v-if="
                  auth.hasRole('editor', 'admin') &&
                  (t.status === 'in_review' || t.status === 'approved')
                "
                :to="`/review/${t.id}`"
                class="btn btn-sm btn-primary"
                >Review</RouterLink
              >

              <!-- Unpublish (admin, published) -->
              <button
                v-if="auth.hasRole('admin') && t.status === 'published'"
                type="button"
                class="btn btn-sm"
                :disabled="actioning === t.id + 'unpublish'"
                @click="doTransition(t.id, 'unpublish', 'Unpublished')"
              >
                Unpublish
              </button>

              <button
                type="button"
                class="btn-icon"
                title="Open in builder"
                :aria-label="`Open in builder: ${t.title}`"
                @click="router.push(`/builder/${t.id}`)"
              >
                <AppIcon icon="edit" size="18" />
              </button>

              <!-- View (published only) -->
              <RouterLink
                v-if="t.status === 'published'"
                :to="`/tutorial/${t.slug}`"
                class="btn-icon"
                title="View tutorial"
                :aria-label="`View tutorial: ${t.title}`"
              >
                <AppIcon icon="open_in_new" size="18" />
              </RouterLink>

              <!-- Delete (admin only, and only what is archived) -->
              <button
                v-if="auth.hasRole('admin') && t.status === 'archived'"
                type="button"
                class="btn-icon hover:!text-st-danger"
                title="Delete tutorial"
                :aria-label="`Delete tutorial: ${t.title}`"
                @click="deleteTutorial(t)"
              >
                <AppIcon icon="delete" size="18" />
              </button>
            </div>
          </div>
        </div>
      </section>

      <!-- Series (PRD SER-6, SER-10): authors see their own, editors and admins all -->
      <section class="mt-12" aria-labelledby="dash-series-heading">
        <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
          <h2 id="dash-series-heading" class="display text-[20px] font-semibold">Series</h2>
          <RouterLink to="/series/edit/new" class="btn">
            <AppIcon icon="add" size="16" />New series
          </RouterLink>
        </div>
        <p v-if="seriesError" class="text-[14px] text-b-muted">The series couldn’t be loaded.</p>
        <p v-else-if="seriesList && !seriesList.length" class="text-[14px] text-b-muted">
          No series yet. A series puts several tutorials of one project on a page of their own.
        </p>
        <ul
          v-else-if="seriesList"
          class="divide-y divide-b-border rounded-brand border border-b-border bg-b-card"
        >
          <li
            v-for="s in seriesList"
            :key="s.id"
            class="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 md:flex-nowrap"
          >
            <span class="shrink-0 md:w-[92px]"><StatusChip :status="s.status" /></span>
            <div class="min-w-0 max-md:order-first max-md:basis-full md:flex-1">
              <p class="text-[14px] font-semibold leading-snug md:truncate">
                {{ s.title || s.slug }}
              </p>
              <p class="mt-1 font-mono text-[12px] text-b-muted">
                {{ s.tutorial_count }} {{ s.tutorial_count === 1 ? 'tutorial' : 'tutorials' }} · v{{
                  s.latest_version_number
                }}
              </p>
            </div>
            <div class="ml-auto flex items-center gap-1.5">
              <RouterLink :to="`/series/edit/${s.id}`" class="btn btn-sm">
                {{ s.status === 'in_review' && auth.hasRole('editor', 'admin') ? 'Review' : 'Edit'
                }}<span class="sr-only"> {{ s.title }}</span>
              </RouterLink>
              <RouterLink
                v-if="s.status === 'published'"
                :to="`/series/${s.slug}`"
                class="btn btn-sm btn-quiet"
              >
                View<span class="sr-only"> {{ s.title }}</span>
              </RouterLink>
            </div>
          </li>
        </ul>
      </section>
    </div>

    <!-- ── New tutorial ─────────────────────────────────────────────────────── -->
    <VDialog
      v-model="showNew"
      max-width="460"
      persistent
      aria-labelledby="new-tutorial-title"
      @after-enter="titleField?.focus()"
    >
      <VCard class="p-5 sm:p-6" @keydown.esc="showNew = false">
        <h2 id="new-tutorial-title" class="display text-[20px] font-semibold text-b-ink">
          New Tutorial
        </h2>
        <form class="mt-5 flex flex-col gap-4" @submit.prevent="createTutorial">
          <div>
            <label for="new-title" class="field-label">Title</label>
            <input
              id="new-title"
              ref="titleField"
              v-model="newTitle"
              maxlength="200"
              type="text"
              required
              placeholder="e.g. Weather Station Calibration"
              class="field"
            />
          </div>
          <div>
            <label for="new-track" class="field-label">Track</label>
            <select id="new-track" v-model="newCategory" class="field">
              <option value="">No track yet</option>
              <option v-for="t in tracks" :key="t.id" :value="t.name">{{ t.name }}</option>
            </select>
          </div>
          <div>
            <label for="new-description" class="field-label">Description</label>
            <textarea
              id="new-description"
              v-model="newDesc"
              maxlength="2000"
              rows="3"
              placeholder="Brief description…"
              class="field resize-none"
            />
          </div>
          <div class="mt-1 flex flex-wrap justify-end gap-2">
            <button type="button" class="btn btn-quiet" @click="showNew = false">Cancel</button>
            <button type="submit" class="btn btn-primary" :disabled="!newTitle.trim() || creating">
              <AppIcon v-if="creating" icon="progress_activity" size="16" class="animate-spin" />
              {{ creating ? 'Creating…' : 'Create & Open Builder' }}
            </button>
          </div>
        </form>
      </VCard>
    </VDialog>
  </div>
</template>
