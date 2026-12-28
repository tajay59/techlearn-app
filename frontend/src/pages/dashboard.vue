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
import type { Track, TutorialStatus } from '@/types/tutorial'
import type { SeriesSummary } from '@/types/series'

const router = useRouter()
const auth = useAuthStore()
const tutorialStore = useTutorialStore()

const toast = ref<{ msg: string; type: 'ok' | 'err' } | null>(null)
function showToast(msg: string, type: 'ok' | 'err' = 'ok') {
  toast.value = { msg, type }
  setTimeout(() => {
    toast.value = null
  }, 3000)
}

// ── New tutorial dialog ──────────────────────────────────────────────────────
const showNew = ref(false)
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

// ── Delete confirm ───────────────────────────────────────────────────────────
const confirmDeleteId = ref<string | null>(null)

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
    showToast(`Created: ${t.title}`, 'ok')
    showNew.value = false
    newTitle.value = ''
    newDesc.value = ''
    newCategory.value = ''
    router.push(`/builder/${t.id}`)
  } catch (err) {
    showToast(apiErrorMessage(err) ?? 'Create failed', 'err')
  } finally {
    creating.value = false
  }
}

async function deleteTutorial(id: string) {
  try {
    await tutorialStore.remove(id)
    showToast('Deleted', 'ok')
    confirmDeleteId.value = null
  } catch {
    showToast('Delete failed', 'err')
  }
}

async function doTransition(id: string, action: string, label: string) {
  actioning.value = id + action
  try {
    const status = await tutorialStore.transition(id, action)
    showToast(`${label} — ${status.replace('_', ' ')}`, 'ok')
  } catch (err: any) {
    showToast(`Action failed: ${apiErrorMessage(err) ?? ''}`, 'err')
  } finally {
    actioning.value = null
  }
}

function statusBadge(status: TutorialStatus) {
  const map: Record<TutorialStatus, string> = {
    draft: 'bg-gray-100 text-gray-600',
    in_review: 'bg-yellow-100 text-yellow-700',
    approved: 'bg-blue-100 text-blue-700',
    published: 'bg-green-100 text-green-700',
    archived: 'bg-red-100 text-red-600',
  }
  return map[status] ?? 'bg-gray-100 text-gray-500'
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
  <div class="min-h-screen bg-gray-50">
    <!-- Toast -->
    <Transition name="fade">
      <div
        v-if="toast"
        class="fixed top-4 right-4 z-50 flex items-center gap-2 px-4 py-2.5 rounded-xl shadow-lg text-sm font-medium"
        :class="toast.type === 'ok' ? 'bg-green-600 text-white' : 'bg-red-600 text-white'"
      >
        <AppIcon :icon="toast.type === 'ok' ? 'check_circle' : 'error'" class="text-[16px]" />
        {{ toast.msg }}
      </div>
    </Transition>

    <!-- Nav -->
    <nav class="sticky top-0 z-20 bg-white border-b border-gray-200">
      <div class="max-w-6xl mx-auto px-6 h-14 flex items-center justify-between">
        <div class="flex items-center gap-3">
          <RouterLink
            to="/"
            class="flex items-center gap-2 text-gray-600 hover:text-gray-900 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                d="M10 19l-7-7m0 0l7-7m-7 7h18"
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
              />
            </svg>
          </RouterLink>
          <span class="text-sm font-semibold text-gray-900">Dashboard</span>
        </div>
        <div class="flex items-center gap-3">
          <RouterLink
            v-if="auth.hasRole('admin')"
            to="/admin"
            class="text-sm text-gray-500 hover:text-gray-900 transition-colors"
            >Admin</RouterLink
          >
          <RouterLink
            to="/profile"
            class="text-sm text-gray-500 hover:text-gray-900 transition-colors"
            >Profile</RouterLink
          >
          <button
            class="px-4 py-1.5 rounded-xl bg-gray-900 text-white text-sm font-medium hover:bg-gray-700 transition-colors flex items-center gap-1.5"
            @click="openNew()"
          >
            <AppIcon icon="add" class="text-[16px]" />
            New Tutorial
          </button>
        </div>
      </div>
    </nav>

    <main class="max-w-6xl mx-auto px-6 py-10">
      <!-- Series (PRD SER-6, SER-10): authors see their own, editors and admins all -->
      <section class="mb-10" aria-labelledby="dash-series-heading">
        <div class="flex flex-wrap items-center justify-between gap-3 mb-3">
          <h2 id="dash-series-heading" class="display text-[20px] font-semibold text-b-ink">
            Series
          </h2>
          <RouterLink
            to="/series/edit/new"
            class="dash-btn inline-flex items-center gap-1.5 h-9 px-3 rounded-brand border border-b-border2 bg-b-card text-[13px] font-semibold text-b-ink no-underline hover:bg-b-surface"
          >
            <AppIcon icon="add" class="text-[16px]" aria-hidden="true" />New series
          </RouterLink>
        </div>
        <p v-if="seriesError" class="text-[13.5px] text-b-muted">The series couldn’t be loaded.</p>
        <p v-else-if="seriesList && !seriesList.length" class="text-[13.5px] text-b-muted">
          No series yet. A series puts several tutorials of one project on a page of their own.
        </p>
        <ul
          v-else-if="seriesList"
          class="border border-b-border rounded-brand bg-b-card divide-y divide-b-border"
        >
          <li
            v-for="s in seriesList"
            :key="s.id"
            class="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3"
          >
            <span class="font-mono text-[11px] text-b-ink2 w-20 shrink-0">{{
              s.status.replace('_', ' ')
            }}</span>
            <span class="flex-1 min-w-0 text-[14px] font-semibold text-b-ink truncate">{{
              s.title || s.slug
            }}</span>
            <span class="font-mono text-[11px] text-b-muted"
              >{{ s.tutorial_count }} {{ s.tutorial_count === 1 ? 'tutorial' : 'tutorials' }} · v{{
                s.latest_version_number
              }}</span
            >
            <RouterLink
              :to="`/series/edit/${s.id}`"
              class="dash-btn text-[13px] font-semibold text-b-ink underline underline-offset-2 decoration-1"
            >
              {{ s.status === 'in_review' && auth.hasRole('editor', 'admin') ? 'Review' : 'Edit'
              }}<span class="sr-only"> {{ s.title }}</span>
            </RouterLink>
            <RouterLink
              v-if="s.status === 'published'"
              :to="`/series/${s.slug}`"
              class="dash-btn text-[13px] text-b-ink2 underline underline-offset-2 decoration-1"
            >
              View<span class="sr-only"> {{ s.title }}</span>
            </RouterLink>
          </li>
        </ul>
      </section>

      <h2 class="display text-[20px] font-semibold text-b-ink mb-3">Tutorials</h2>

      <!-- Loading -->
      <div v-if="tutorialStore.loading" class="space-y-4">
        <div
          v-for="n in 4"
          :key="n"
          class="h-24 bg-white rounded-2xl border border-gray-100 animate-pulse"
        />
      </div>

      <!-- Empty -->
      <div v-else-if="tutorialStore.tutorials.length === 0" class="text-center py-24">
        <AppIcon icon="article" class="text-5xl text-gray-200 block mb-4" />
        <p class="text-gray-500 font-medium">No tutorials yet</p>
        <p class="text-gray-400 text-sm mt-1 mb-6">Create your first tutorial to get started.</p>
        <button
          class="px-6 py-2.5 rounded-xl bg-gray-900 text-white text-sm font-medium hover:bg-gray-700 transition-colors"
          @click="openNew()"
        >
          Create Tutorial
        </button>
      </div>

      <!-- Tutorial list -->
      <div v-else class="space-y-3">
        <div
          v-for="t in tutorialStore.tutorials"
          :key="t.id"
          class="bg-white rounded-2xl border border-gray-200 px-6 py-4 flex items-center gap-4 hover:border-gray-300 transition-colors"
        >
          <!-- Status dot -->
          <div class="shrink-0">
            <span
              class="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full"
              :class="statusBadge(t.status)"
              >{{ t.status.replace('_', ' ') }}</span
            >
          </div>

          <!-- Info -->
          <div class="flex-1 min-w-0">
            <p class="text-sm font-semibold text-gray-900 truncate">{{ t.title }}</p>
            <p class="text-xs text-gray-400 mt-0.5">
              <span v-if="t.category" class="mr-2">{{ t.category }}</span>
              Updated {{ formatDate(t.updated_at) }}
            </p>
          </div>

          <!-- Workflow actions -->
          <div class="flex items-center gap-2 shrink-0">
            <!-- Submit for review (author, draft) -->
            <button
              v-if="auth.hasRole('author', 'editor', 'admin') && t.status === 'draft'"
              :disabled="actioning === t.id + 'submit'"
              class="px-3 py-1.5 rounded-lg border border-blue-200 text-blue-600 text-xs font-medium hover:bg-blue-50 disabled:opacity-50 transition-colors"
              @click="doTransition(t.id, 'submit', 'Submitted for review')"
            >
              Submit
            </button>

            <!-- Take it back before anyone approves it (its author, in_review) -->
            <button
              v-if="t.status === 'in_review' && t.author_id === auth.user?.id"
              :disabled="actioning === t.id + 'withdraw'"
              class="px-3 py-1.5 rounded-lg border border-gray-200 text-gray-700 text-xs font-medium hover:bg-gray-50 disabled:opacity-50 transition-colors"
              @click="doTransition(t.id, 'withdraw', 'Taken back')"
            >
              Take back
            </button>

            <!-- Review the pinned version (editor/admin; ADR-0009) -->
            <RouterLink
              v-if="
                auth.hasRole('editor', 'admin') &&
                (t.status === 'in_review' || t.status === 'approved')
              "
              :to="`/review/${t.id}`"
              class="px-3 py-1.5 rounded-lg border border-gray-200 text-gray-700 text-xs font-medium hover:bg-gray-50 transition-colors"
              >Review</RouterLink
            >

            <!-- Request changes (editor/admin, in_review or approved) -->
            <button
              v-if="
                auth.hasRole('editor', 'admin') &&
                (t.status === 'in_review' || t.status === 'approved')
              "
              :disabled="actioning === t.id + 'request-changes'"
              class="px-3 py-1.5 rounded-lg border border-yellow-200 text-yellow-700 text-xs font-medium hover:bg-yellow-50 disabled:opacity-50 transition-colors"
              @click="doTransition(t.id, 'request-changes', 'Changes requested')"
            >
              Request Changes
            </button>

            <!-- Approve (editor/admin, in_review) -->
            <button
              v-if="auth.hasRole('editor', 'admin') && t.status === 'in_review'"
              :disabled="actioning === t.id + 'approve'"
              class="px-3 py-1.5 rounded-lg border border-blue-200 text-blue-600 text-xs font-medium hover:bg-blue-50 disabled:opacity-50 transition-colors"
              @click="doTransition(t.id, 'approve', 'Approved')"
            >
              Approve
            </button>

            <!-- Publish (admin, approved) -->
            <button
              v-if="auth.hasRole('admin') && t.status === 'approved'"
              :disabled="actioning === t.id + 'publish'"
              class="px-3 py-1.5 rounded-lg border border-green-200 text-green-700 text-xs font-medium hover:bg-green-50 disabled:opacity-50 transition-colors"
              @click="doTransition(t.id, 'publish', 'Published')"
            >
              Publish
            </button>

            <!-- Unpublish (admin, published) -->
            <button
              v-if="auth.hasRole('admin') && t.status === 'published'"
              :disabled="actioning === t.id + 'unpublish'"
              class="px-3 py-1.5 rounded-lg border border-gray-200 text-gray-600 text-xs font-medium hover:bg-gray-50 disabled:opacity-50 transition-colors"
              @click="doTransition(t.id, 'unpublish', 'Unpublished')"
            >
              Unpublish
            </button>

            <!-- Edit (open builder) -->
            <button
              class="w-8 h-8 rounded-lg flex items-center justify-center text-gray-500 hover:bg-gray-100 transition-colors"
              title="Open in builder"
              @click="router.push(`/builder/${t.id}`)"
            >
              <AppIcon icon="edit" class="text-[18px]" />
            </button>

            <!-- View (published only) -->
            <RouterLink
              v-if="t.status === 'published'"
              :to="`/tutorial/${t.slug}`"
              class="w-8 h-8 rounded-lg flex items-center justify-center text-gray-500 hover:bg-gray-100 transition-colors"
              title="View tutorial"
            >
              <AppIcon icon="open_in_new" class="text-[18px]" />
            </RouterLink>

            <!-- Delete (admin only) -->
            <button
              v-if="auth.hasRole('admin')"
              class="w-8 h-8 rounded-lg flex items-center justify-center text-red-400 hover:bg-red-50 transition-colors"
              title="Delete tutorial"
              @click="confirmDeleteId = t.id"
            >
              <AppIcon icon="delete" class="text-[18px]" />
            </button>
          </div>
        </div>
      </div>
    </main>

    <!-- ── New tutorial modal ──────────────────────────────────────────────── -->
    <div
      v-if="showNew"
      class="fixed inset-0 bg-gray-900/60 backdrop-blur-sm flex items-center justify-center z-50 px-4"
    >
      <div class="bg-white rounded-2xl shadow-2xl p-8 w-full max-w-md">
        <h2 class="text-xl font-bold text-gray-900 mb-6">New Tutorial</h2>
        <div class="space-y-4">
          <div>
            <label class="block text-xs font-medium text-gray-600 mb-1.5"
              >Title <span class="text-red-500">*</span></label
            >
            <input
              v-model="newTitle"
              maxlength="200"
              type="text"
              placeholder="e.g. Weather Station Calibration"
              class="w-full px-4 py-2.5 rounded-xl border border-gray-200 text-sm focus:outline-none focus:border-blue-400 focus:ring-2 focus:ring-blue-100 transition-all"
              @keyup.enter="createTutorial"
            />
          </div>
          <div>
            <label for="new-track" class="block text-xs font-medium text-gray-600 mb-1.5"
              >Track</label
            >
            <select
              id="new-track"
              v-model="newCategory"
              class="w-full px-4 py-2.5 rounded-xl border border-gray-200 text-sm focus:outline-none focus:border-blue-400 focus:ring-2 focus:ring-blue-100 transition-all"
            >
              <option value="">No track yet</option>
              <option v-for="t in tracks" :key="t.id" :value="t.name">{{ t.name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-medium text-gray-600 mb-1.5">Description</label>
            <textarea
              v-model="newDesc"
              maxlength="2000"
              rows="3"
              placeholder="Brief description…"
              class="w-full px-4 py-2.5 rounded-xl border border-gray-200 text-sm resize-none focus:outline-none focus:border-blue-400 focus:ring-2 focus:ring-blue-100 transition-all"
            />
          </div>
        </div>
        <div class="flex gap-3 mt-6">
          <button
            class="flex-1 py-2.5 rounded-xl border border-gray-200 text-sm text-gray-600 hover:bg-gray-50 transition-colors"
            @click="showNew = false"
          >
            Cancel
          </button>
          <button
            :disabled="!newTitle.trim() || creating"
            class="flex-1 py-2.5 rounded-xl bg-gray-900 text-white text-sm font-medium hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            @click="createTutorial"
          >
            <AppIcon
              icon="progress_activity"
              class="text-[15px] animate-spin mr-1 align-middle"
              v-if="creating"
            />
            {{ creating ? 'Creating…' : 'Create & Open Builder' }}
          </button>
        </div>
      </div>
    </div>

    <!-- ── Delete confirm modal ───────────────────────────────────────────── -->
    <div
      v-if="confirmDeleteId"
      class="fixed inset-0 bg-gray-900/60 backdrop-blur-sm flex items-center justify-center z-50 px-4"
    >
      <div class="bg-white rounded-2xl shadow-2xl p-8 w-full max-w-sm text-center">
        <AppIcon icon="delete_forever" class="text-4xl text-red-400 block mb-4" />
        <h2 class="text-lg font-bold text-gray-900 mb-2">Delete tutorial?</h2>
        <p class="text-sm text-gray-500 mb-6">
          This action cannot be undone. Its versions and readers' progress are permanently deleted
          too.
        </p>
        <div class="flex gap-3">
          <button
            class="flex-1 py-2.5 rounded-xl border border-gray-200 text-sm text-gray-600 hover:bg-gray-50 transition-colors"
            @click="confirmDeleteId = null"
          >
            Cancel
          </button>
          <button
            class="flex-1 py-2.5 rounded-xl bg-red-600 text-white text-sm font-medium hover:bg-red-700 transition-colors"
            @click="deleteTutorial(confirmDeleteId!)"
          >
            Delete
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}
.animate-spin {
  animation: spin 0.8s linear infinite;
}
.dash-btn:focus-visible {
  outline: 2px solid var(--b-ink);
  outline-offset: 2px;
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
