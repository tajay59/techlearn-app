<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["author", "editor", "admin"] } }
</route>

<script setup lang="ts">
// The series editor (PRD SER-6 to SER-10): the series page's details, its
// tutorials in order, and the review workflow. `/series/edit/new` creates one.
// Each save is a new version; a save made from an older version is refused,
// so two people can't overwrite each other's work. The page readers see
// changes only when an editor or admin approves it and an admin publishes it,
// or, once published, when an editor or admin pushes a version live.
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'
import api from '@/composables/useApi'
import { useAuthStore } from '@/stores/auth'
import { apiErrorMessage, problemKind } from '@/utils/apiError'
import { objectId, seriesUrl, type SeriesAction } from '@/utils/seriesUrl'
import { useConfirm } from '@/composables/useConfirm'
import { archiveQuestion } from '@/utils/questions'
import { setPageMeta } from '@/utils/pageMeta'
import { useMediaUrl } from '@/composables/useMediaUrl'
import type { Track, TutorialDifficulty } from '@/types/tutorial'
import type {
  PublicSeries,
  SeriesEditorData,
  SeriesItemState,
  SeriesWorkflow,
} from '@/types/series'
import SeriesPartsEditor from '@/components/series/SeriesPartsEditor.vue'
import SeriesView from '@/components/series/SeriesView.vue'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'

const route = useRoute('/series/edit/[id]')
const router = useRouter()
const auth = useAuthStore()
const confirm = useConfirm()
const { mediaUrl } = useMediaUrl()

const isNew = computed(() => route.params.id === 'new')
// Every request below is built from this checked ID, never from a reply: a
// route ID with "../" in it would otherwise reach another API route with the
// editor's token, and a forged reply could steer the workflow buttons
// (Security model TH-65). An ID that isn't a plain ObjectId loads nothing.
const seriesId = computed(() => (isNew.value ? undefined : objectId(route.params.id)))

/** The URL for this series, or a thrown error that sends nothing. */
function url(action?: SeriesAction): string {
  const u = seriesUrl(seriesId.value, action)
  if (!u) throw new Error('not a series ID')
  return u
}
const data = ref<SeriesEditorData | null>(null)
const tracks = ref<Track[]>([])
const loading = ref(true)
const loadError = ref('')

// ── The form ─────────────────────────────────────────────────────────────────
const title = ref('')
const slug = ref('')
const summary = ref('')
const whatYouBuild = ref('')
const difficulty = ref<TutorialDifficulty | ''>('')
const trackId = ref('')
const coverId = ref<string | null>(null)
const items = ref<SeriesItemState[]>([])
const pickerOpen = ref(false)

function fill(d: SeriesEditorData) {
  // A reply for some other record (or not a series at all) is never shown.
  if (!objectId(d?.id) || (seriesId.value && d.id.toLowerCase() !== seriesId.value.toLowerCase())) {
    throw new Error('not this series')
  }
  data.value = d
  title.value = d.content.title
  slug.value = d.slug
  summary.value = d.content.summary
  whatYouBuild.value = d.content.what_you_build
  difficulty.value = d.content.difficulty ?? ''
  trackId.value = d.content.track_id ?? ''
  coverId.value = d.content.cover_asset_id
  items.value = d.items.map(i => ({ ...i }))
  savedSnapshot.value = snapshot()
}

function snapshot() {
  return JSON.stringify([
    title.value,
    slug.value,
    summary.value,
    whatYouBuild.value,
    difficulty.value,
    trackId.value,
    coverId.value,
    items.value.map(i => i.tutorial_id),
  ])
}
const savedSnapshot = ref('')
const dirty = computed(() => snapshot() !== savedSnapshot.value)

function content() {
  return {
    title: title.value.trim(),
    summary: summary.value.trim(),
    what_you_build: whatYouBuild.value.trim(),
    cover_asset_id: coverId.value,
    difficulty: difficulty.value || null,
    track_id: trackId.value || null,
    items: items.value.map(i => ({ tutorial_id: i.tutorial_id })),
  }
}

// ── Loading ──────────────────────────────────────────────────────────────────
async function load() {
  loading.value = true
  loadError.value = ''
  try {
    const [tr] = await Promise.allSettled([api.get<Track[]>('/tracks')])
    if (tr.status === 'fulfilled') tracks.value = tr.value.data
    if (isNew.value) {
      data.value = null
      items.value = []
      savedSnapshot.value = snapshot()
    } else if (!seriesId.value) {
      data.value = null
      loadError.value = 'There is no such series.'
    } else {
      fill((await api.get<SeriesEditorData>(url())).data)
    }
    setPageMeta(`${isNew.value ? 'New series' : title.value || 'Series'} · techlearn`)
  } catch (err) {
    loadError.value = apiErrorMessage(err) ?? 'The series couldn’t be loaded.'
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(
  () => route.params.id,
  (now, before) => {
    if (now !== before && !justCreated) load()
  },
)

// ── Saving ───────────────────────────────────────────────────────────────────
const saving = ref(false)
const message = ref<{ text: string; kind: 'ok' | 'err' } | null>(null)
/** The number of the version someone else saved while this form was open. */
const newer = ref<number | null>(null)
let justCreated = false

/** What the server knows about the series now. The form stays as it is: the
 *  author may have typed on, or may have a newer version to look at first. */
async function refreshData() {
  const now = (await api.get<SeriesEditorData>(url())).data
  if (objectId(now?.id)?.toLowerCase() !== seriesId.value?.toLowerCase()) return
  // A version saved by someone else since then is still refused at the next save
  data.value = { ...now, version_number: data.value!.version_number }
  const known = new Map(now.items.map(i => [i.tutorial_id, i]))
  items.value = items.value.map(i => ({ ...i, ...known.get(i.tutorial_id) }))
}

/** `over`: on top of the newer version, after the author was told about it. */
async function save(over = false) {
  if (!title.value.trim()) {
    message.value = { text: 'Give the series a title.', kind: 'err' }
    return
  }
  saving.value = true
  message.value = null
  const theirs = newer.value
  const base = (over && theirs) || data.value?.version_number
  newer.value = null
  const sent = snapshot()
  try {
    if (isNew.value) {
      const body = { slug: slug.value.trim() || undefined, content: content() }
      const res = await api.post<SeriesEditorData>('/series', body)
      const newId = objectId(res.data?.id)
      if (!newId) throw new Error('not a series ID')
      justCreated = true
      await router.replace(`/series/edit/${newId}`)
      fill(res.data)
      justCreated = false
      message.value = { text: 'Series created as version 1.', kind: 'ok' }
    } else if (data.value) {
      const res = await api.put<{ version_number: number }>(url('content'), {
        base_version_number: base,
        content: content(),
      })
      savedSnapshot.value = sent // what was typed meanwhile is still unsaved
      data.value = { ...data.value, version_number: res.data.version_number }
      message.value = { text: `Saved as version ${res.data.version_number}.`, kind: 'ok' }
      await refreshData().catch(() => {}) // it is saved, whatever this says
    }
  } catch (err) {
    if (problemKind(err) === 'edited-meanwhile') await foundNewer()
    else {
      newer.value = theirs
      message.value = { text: apiErrorMessage(err) ?? 'The series couldn’t be saved.', kind: 'err' }
    }
  } finally {
    saving.value = false
  }
}

async function foundNewer() {
  try {
    const latest = (await api.get<SeriesEditorData>(url())).data
    newer.value = latest.version_number
    message.value = {
      text: `Not saved: someone saved version ${latest.version_number} meanwhile. Your changes are still in the form. “Latest saved” under Preview shows theirs.`,
      kind: 'err',
    }
  } catch {
    message.value = {
      text: 'Not saved: someone saved this series meanwhile. Your changes are still in the form.',
      kind: 'err',
    }
  }
}

async function loadNewer() {
  const go = await confirm({
    title: 'Load the newer version?',
    message: 'It replaces everything in the form, and your changes are lost.',
    accept: 'Load it',
    danger: true,
  })
  if (!go) return
  newer.value = null
  message.value = null
  await load()
}

// ── Workflow (the tutorial rules; see tutorial-svc utils/series.py) ──────────
const acting = ref('')
const isAuthor = computed(() => !!data.value && auth.user?.id === data.value.author_id)
const isEditor = computed(() => auth.hasRole('editor', 'admin'))
const isAdmin = computed(() => auth.hasRole('admin'))
const maySubmit = computed(() => isAuthor.value || (isAdmin.value && !!data.value?.author_gone))
const status = computed(() => data.value?.status ?? 'draft')
const latestIsLive = computed(
  () => !!data.value && data.value.version_id === data.value.workflow.published_version_id,
)

// The form shows the latest save, which isn't always what a review step is about
const newerThanReviewed = computed(() => {
  const wf = data.value?.workflow
  const pin =
    status.value === 'in_review'
      ? wf?.review_version_id
      : status.value === 'approved'
        ? wf?.approved_version_id
        : null
  return !!pin && pin !== data.value?.version_id
})

const actions = computed(() => {
  const s = status.value
  const out: { action: SeriesAction; label: string; primary?: boolean }[] = []
  if (s === 'draft' && maySubmit.value)
    out.push({ action: 'submit', label: 'Submit for review', primary: true })
  if (s === 'in_review' && isEditor.value) {
    out.push({ action: 'approve', label: 'Approve the version under review', primary: true })
  }
  if (s === 'approved' && isAdmin.value)
    out.push({ action: 'publish', label: 'Publish the series page', primary: true })
  if ((s === 'in_review' || s === 'approved') && isEditor.value)
    out.push({ action: 'request-changes', label: 'Request changes' })
  if (s === 'in_review' && isAuthor.value) out.push({ action: 'withdraw', label: 'Take it back' })
  if (s === 'published' && isEditor.value && !latestIsLive.value)
    out.push({ action: 'push-live', label: 'Push the latest version live', primary: true })
  if (s === 'published' && isAdmin.value) out.push({ action: 'unpublish', label: 'Unpublish' })
  if (s !== 'archived' && isAdmin.value) out.push({ action: 'archive', label: 'Archive' })
  if (s === 'archived' && isAdmin.value)
    out.push({ action: 'unarchive', label: 'Bring back as a draft' })
  return out
})

const STATUS_TEXT: Record<string, string> = {
  draft: 'Draft. Readers can’t see it.',
  in_review:
    'In review. An editor or admin reads the version you submitted; saves made now need a new review.',
  approved: 'Approved. An admin publishes it; until then readers can’t see it.',
  published:
    'Published. Readers see the approved version. Saving makes a new version that reaches readers only when an editor or admin pushes it live.',
  archived: 'Archived. Readers can’t see it, and its tutorials are free to join another series.',
}

async function act(action: SeriesAction) {
  if (!data.value) return
  if (dirty.value) {
    message.value = { text: 'Save your changes first.', kind: 'err' }
    return
  }
  if (
    action === 'archive' &&
    !(await confirm(archiveQuestion('series', data.value.content.title, data.value.status)))
  )
    return
  acting.value = action
  message.value = null
  try {
    let body: { version_id: string } | undefined
    if (action === 'push-live') {
      const versionId = objectId(data.value.version_id)
      if (!versionId) throw new Error('not a version ID')
      body = { version_id: versionId }
    }
    const res = await api.post<SeriesWorkflow>(url(action), body)
    fill((await api.get<SeriesEditorData>(url())).data)
    message.value = {
      text: `Done: the series is now ${res.data.status.replace('_', ' ')}.`,
      kind: 'ok',
    }
    if (previewWhich.value) await showPreview(previewWhich.value)
  } catch (err) {
    message.value = { text: apiErrorMessage(err) ?? 'That didn’t work.', kind: 'err' }
  } finally {
    acting.value = ''
  }
}

// ── Preview: exactly what readers would see ──────────────────────────────────
const preview = ref<PublicSeries | null>(null)
const previewWhich = ref<'' | 'latest' | 'review' | 'published'>('')
const previewError = ref('')

async function showPreview(which: 'latest' | 'review' | 'published') {
  if (!data.value) return
  previewWhich.value = which
  previewError.value = ''
  try {
    preview.value = (
      await api.get<PublicSeries>(url('preview'), { params: { version: which } })
    ).data
  } catch (err) {
    preview.value = null
    previewError.value = apiErrorMessage(err) ?? 'There is no such version.'
  }
}

const previewChoices = computed(() => {
  const wf = data.value?.workflow
  const out: { which: 'latest' | 'review' | 'published'; label: string }[] = [
    { which: 'latest', label: 'Latest saved' },
  ]
  if (wf?.review_version_id && (status.value === 'in_review' || status.value === 'approved'))
    out.push({ which: 'review', label: 'Under review' })
  if (wf?.published_version_id) out.push({ which: 'published', label: 'What readers see' })
  return out
})

// ── Leaving with unsaved changes ─────────────────────────────────────────────
function beforeUnload(e: BeforeUnloadEvent) {
  if (dirty.value) e.preventDefault()
}
onMounted(() => window.addEventListener('beforeunload', beforeUnload))
onBeforeUnmount(() => window.removeEventListener('beforeunload', beforeUnload))
onBeforeRouteLeave(() =>
  dirty.value && !justCreated ? window.confirm('Leave without saving your changes?') : true,
)
</script>

<template>
  <div class="min-h-screen bg-b-surface font-sans text-b-ink">
    <nav class="bg-b-card border-b border-b-border" aria-label="Series editor">
      <div class="max-w-5xl mx-auto px-4 sm:px-6 h-14 flex items-center gap-3">
        <RouterLink
          to="/dashboard"
          class="text-[13px] text-b-ink2 underline underline-offset-2 decoration-1 hover:text-b-ink"
          >← Dashboard</RouterLink
        >
        <span class="flex-1" />
        <RouterLink
          v-if="data?.status === 'published'"
          :to="`/series/${data.slug}`"
          class="text-[13px] text-b-ink2 underline underline-offset-2 decoration-1 hover:text-b-ink"
          >View the series page</RouterLink
        >
      </div>
    </nav>

    <main class="max-w-5xl mx-auto px-4 sm:px-6 py-8">
      <h1 class="display text-[28px] font-semibold text-b-ink mb-1">
        {{ isNew ? 'New series' : 'Edit series' }}
      </h1>
      <p class="text-[14px] text-b-muted mb-6 max-w-[640px]">
        A project in several tutorials, with its own page. Each tutorial is still reviewed and
        published on its own; the ones not published yet show on the series page as “coming soon”.
      </p>

      <div v-if="loading" class="space-y-3" aria-busy="true" aria-label="Loading the series">
        <div v-for="n in 4" :key="n" class="h-12 rounded-brand bg-b-surface2 animate-pulse" />
      </div>

      <div
        v-else-if="loadError"
        role="alert"
        class="border border-b-border rounded-brand bg-b-card p-6"
      >
        <p class="text-[14px] text-b-ink mb-3">{{ loadError }}</p>
        <button type="button" class="btn-secondary h-10 px-4" @click="load">Try again</button>
      </div>

      <template v-else>
        <!-- Status and workflow -->
        <section
          v-if="data"
          class="border border-b-border rounded-brand bg-b-card p-4 sm:p-5 mb-6"
          aria-labelledby="series-status-heading"
        >
          <h2 id="series-status-heading" class="sr-only">Status</h2>
          <p class="text-[14px] text-b-ink mb-1">
            <span class="font-mono text-[11px] text-b-muted mr-2">v{{ data.version_number }}</span
            >{{ STATUS_TEXT[data.status] }}
          </p>
          <p class="font-mono text-[11px] text-b-muted mb-3">/series/{{ data.slug }}</p>
          <p v-if="newerThanReviewed" class="text-[13px] text-b-ink mb-3 max-w-[640px]">
            The form below was saved after the version
            {{ status === 'approved' ? 'that was approved' : 'under review' }}. To read that
            version, choose “Under review” in the preview.
          </p>
          <div v-if="actions.length" class="flex flex-wrap gap-2">
            <button
              v-for="a in actions"
              :key="a.action"
              type="button"
              :class="a.primary ? 'btn-primary' : 'btn-secondary'"
              class="h-10 px-4 text-[13.5px]"
              :disabled="!!acting || saving"
              @click="act(a.action)"
            >
              {{ acting === a.action ? 'Working…' : a.label }}
            </button>
          </div>
          <p v-if="dirty && actions.length" class="text-[12px] text-b-muted mt-2">
            You have unsaved changes: save them before a review step.
          </p>
        </section>

        <form
          class="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]"
          novalidate
          @submit.prevent="save()"
        >
          <!-- Details -->
          <fieldset
            class="min-w-0 border border-b-border rounded-brand bg-b-card p-4 sm:p-5 grid gap-4 content-start"
          >
            <legend class="px-1 text-[13px] font-semibold text-b-ink">The series page</legend>
            <div>
              <label for="s-title" class="lbl">Title <span aria-hidden="true">*</span></label>
              <input
                id="s-title"
                v-model="title"
                class="field w-full"
                maxlength="200"
                required
                aria-required="true"
              />
            </div>
            <div>
              <label for="s-slug" class="lbl">Web address</label>
              <div class="flex items-center gap-1">
                <span class="font-mono text-[12px] text-b-muted">/series/</span>
                <input
                  id="s-slug"
                  v-model="slug"
                  class="field w-full font-mono"
                  maxlength="100"
                  :disabled="!isNew"
                  aria-describedby="s-slug-hint"
                  pattern="[a-z0-9]+(-[a-z0-9]+)*"
                  :placeholder="isNew ? 'made from the title' : ''"
                />
              </div>
              <p id="s-slug-hint" class="hint">
                {{
                  isNew
                    ? 'Small letters, digits and single hyphens. It can’t be changed once the series is created.'
                    : 'Fixed: links to the series keep working.'
                }}
              </p>
            </div>
            <div>
              <label for="s-summary" class="lbl">Summary</label>
              <textarea
                id="s-summary"
                v-model="summary"
                class="field area w-full"
                rows="4"
                maxlength="2000"
                aria-describedby="s-summary-hint"
              />
              <p id="s-summary-hint" class="hint">
                Needed before review. Shown under the title and in lists.
              </p>
            </div>
            <div>
              <label for="s-build" class="lbl">What readers will build</label>
              <textarea
                id="s-build"
                v-model="whatYouBuild"
                class="field area w-full"
                rows="3"
                maxlength="2000"
              />
            </div>
            <div class="grid gap-4 sm:grid-cols-2">
              <div>
                <label for="s-diff" class="lbl">Difficulty</label>
                <select id="s-diff" v-model="difficulty" class="field w-full">
                  <option value="">Not set</option>
                  <option value="beginner">Beginner</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                </select>
              </div>
              <div>
                <label for="s-track" class="lbl">Track</label>
                <select id="s-track" v-model="trackId" class="field w-full">
                  <option value="">No track</option>
                  <option v-for="t in tracks" :key="t.id" :value="t.id">{{ t.name }}</option>
                </select>
              </div>
            </div>
            <div>
              <span id="s-cover-label" class="lbl">Cover image</span>
              <div class="flex items-center gap-3">
                <img
                  v-if="coverId"
                  :src="mediaUrl(coverId) ?? ''"
                  alt="The cover image"
                  class="w-28 aspect-[4/3] object-cover rounded-brand border border-b-border"
                />
                <span v-else class="text-[13px] text-b-muted"
                  >None yet: the page works without one.</span
                >
                <button
                  type="button"
                  class="btn-secondary h-9 px-3 text-[13px]"
                  aria-describedby="s-cover-label"
                  @click="pickerOpen = true"
                >
                  {{ coverId ? 'Change' : 'Choose' }}
                </button>
                <button
                  v-if="coverId"
                  type="button"
                  class="btn-secondary h-9 px-3 text-[13px]"
                  @click="coverId = null"
                >
                  Remove
                </button>
              </div>
            </div>
          </fieldset>

          <!-- Parts -->
          <fieldset
            class="min-w-0 border border-b-border rounded-brand bg-b-card p-4 sm:p-5 content-start"
          >
            <legend class="px-1 text-[13px] font-semibold text-b-ink">Tutorials, in order</legend>
            <SeriesPartsEditor
              v-model="items"
              :series-id="data?.id ?? null"
              :can-add-others="isEditor"
            />
          </fieldset>

          <div class="lg:col-span-2 flex flex-wrap items-center gap-3">
            <button
              type="submit"
              class="btn-primary h-10 px-5 text-[13.5px]"
              :disabled="saving || (!dirty && !isNew) || data?.status === 'archived'"
            >
              {{ saving ? 'Saving…' : isNew ? 'Create the series' : 'Save a new version' }}
            </button>
            <span v-if="!dirty && !isNew" class="text-[13px] text-b-muted"
              >No unsaved changes.</span
            >
            <p
              v-if="message"
              :role="message.kind === 'err' ? 'alert' : 'status'"
              class="text-[13.5px]"
              :class="message.kind === 'err' ? 'text-b-ink font-semibold' : 'text-b-ink2'"
            >
              <AppIcon
                :icon="message.kind === 'err' ? 'error' : 'check_circle'"
                class="text-[15px] mr-1"
                aria-hidden="true"
              />{{ message.text }}
            </p>
            <div v-if="newer" class="flex flex-wrap gap-2">
              <button
                type="button"
                class="btn-secondary h-9 px-3 text-[13px]"
                :disabled="saving"
                @click="save(true)"
              >
                Save mine on top
              </button>
              <button
                type="button"
                class="btn-secondary h-9 px-3 text-[13px]"
                :disabled="saving"
                @click="loadNewer"
              >
                Load version {{ newer }}
              </button>
            </div>
          </div>
        </form>

        <!-- Preview -->
        <section v-if="data" class="mt-10" aria-labelledby="series-preview-heading">
          <h2 id="series-preview-heading" class="display text-[20px] font-semibold text-b-ink mb-1">
            Preview
          </h2>
          <p class="text-[13.5px] text-b-muted mb-3">
            The series page as readers would see that version, with each tutorial as it is now.
          </p>
          <div class="flex flex-wrap gap-2 mb-4" role="group" aria-label="Version to preview">
            <button
              v-for="c in previewChoices"
              :key="c.which"
              type="button"
              class="btn-secondary h-9 px-3 text-[13px]"
              :aria-pressed="previewWhich === c.which"
              @click="showPreview(c.which)"
            >
              {{ c.label }}
            </button>
          </div>
          <p v-if="previewError" role="alert" class="text-[13.5px] text-b-ink">
            {{ previewError }}
          </p>
          <div
            v-else-if="preview"
            class="border border-b-border2 rounded-brand overflow-hidden bg-b-surface"
          >
            <p
              class="font-mono text-[11px] text-b-muted px-4 py-2 border-b border-b-border bg-b-card"
            >
              Preview of version {{ preview.preview_version_number }}
            </p>
            <SeriesView :series="preview" :heading-level="2" />
          </div>
        </section>
      </template>
    </main>

    <AssetPickerDialog
      v-model="pickerOpen"
      :types="['image']"
      :current-value="coverId ?? undefined"
      @select="id => (coverId = id)"
    />
  </div>
</template>

<style scoped>
.lbl {
  display: block;
  font-size: 13px;
  font-weight: 600;
  color: var(--b-ink);
  margin-bottom: 4px;
}
.hint {
  font-size: 12px;
  color: var(--b-muted);
  margin-top: 4px;
}
.field {
  height: 40px;
  padding: 0 12px;
  border: 1px solid var(--b-border-2);
  border-radius: var(--brand-radius);
  background: var(--b-card);
  color: var(--b-ink);
  font-size: 14px;
}
.field.area {
  height: auto;
  padding: 8px 12px;
  line-height: 1.5;
  resize: vertical;
}
.field:disabled {
  background: var(--b-surface);
  color: var(--b-ink-2);
}
.btn-primary {
  background: var(--brand-primary);
  color: var(--b-card);
  border-radius: var(--brand-radius);
  font-weight: 600;
}
.btn-primary:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
.btn-secondary {
  border: 1px solid var(--b-border-2);
  border-radius: var(--brand-radius);
  background: var(--b-card);
  color: var(--b-ink);
  font-weight: 600;
}
.btn-secondary:hover:not(:disabled) {
  background: var(--b-surface);
}
.btn-secondary[aria-pressed='true'] {
  background: var(--b-sky);
  border-color: var(--b-ink-2);
  color: var(--b-ink);
}
.btn-primary:focus-visible,
.btn-secondary:focus-visible,
.field:focus-visible,
a:focus-visible,
button:focus-visible {
  outline: 2px solid var(--b-ink);
  outline-offset: 2px;
}
@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.45;
  }
}
.animate-pulse {
  animation: pulse 1.5s ease-in-out infinite;
}
@media (prefers-reduced-motion: reduce) {
  .animate-pulse {
    animation: none;
  }
}
</style>
