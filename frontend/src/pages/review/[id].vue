<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["editor", "admin"] } }
</route>

<script setup lang="ts">
// Review screen (ADR-0009): shows exactly the version that approve and
// publish act on, the one pinned at submission, not the author's latest
// draft. Later saves by the author never appear here.
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import api from '@/composables/useApi'
import { useConfirm } from '@/composables/useConfirm'
import { loadFontsIn } from '@/utils/tutorialFonts'
import { safeCssValue } from '@/utils/safeCssValue'
import { useAuthStore } from '@/stores/auth'
import type { Tutorial, Block, PageTree } from '@/types/tutorial'
import SiteNav from '@/components/SiteNav.vue'
import StatusChip from '@/components/shared/StatusChip.vue'
import ViewerBlock from '@/components/viewer/ViewerBlock.vue'
import { apiErrorMessage } from '@/utils/apiError'

const route = useRoute()
const auth = useAuthStore()
const confirm = useConfirm()
const tutorialId = String((route.params as { id?: string }).id ?? '')

const tutorial = ref<Tutorial | null>(null)
const pageTree = ref<PageTree | null>(null)
const versionNumber = ref<number | null>(null)
const loading = ref(true)
const error = ref('')
const acting = ref('')
const message = ref('')

const pinnedVersionId = computed(() => {
  const t = tutorial.value
  if (!t) return null
  if (t.status === 'in_review') return t.workflow?.review_version_id ?? null
  if (t.status === 'approved') return t.workflow?.approved_version_id ?? null
  if (t.status === 'published') return t.published_version_id ?? null
  return null
})

const blocks = computed<Block[]>(() =>
  (pageTree.value?.layout ?? [])
    .filter(b => b.visible)
    .sort((a, b) => a.display_order - b.display_order),
)

const actions = computed(() => {
  const s = tutorial.value?.status
  const role = auth.role ?? ''
  const list: { action: string; label: string; primary?: boolean }[] = []
  if (s === 'in_review' && (role === 'editor' || role === 'admin')) {
    list.push({ action: 'approve', label: 'Approve this version', primary: true })
  }
  if (s === 'approved' && role === 'admin') {
    list.push({ action: 'publish', label: 'Publish this version', primary: true })
  }
  if ((s === 'in_review' || s === 'approved') && (role === 'editor' || role === 'admin')) {
    list.push({ action: 'request-changes', label: 'Request changes' })
  }
  return list
})

const DONE: Record<string, string> = {
  approve: 'Approved. An admin can now publish this version.',
  'request-changes': 'Sent back to the author as a draft.',
  publish: 'Published. Readers now see this version.',
}

// Names the version, so that the answer is about what was just read
const QUESTION: Record<string, { title: string; message: string; accept: string }> = {
  approve: {
    title: 'Approve version {n}?',
    message: 'You have read it as readers will see it. An admin can then publish it.',
    accept: 'Approve',
  },
  publish: {
    title: 'Publish version {n}?',
    message: 'Readers see this version at once.',
    accept: 'Publish',
  },
}

const COL_SPAN: Record<number, string> = {
  1: 'col-span-12 md:col-span-1',
  2: 'col-span-12 md:col-span-2',
  3: 'col-span-12 md:col-span-3',
  4: 'col-span-12 md:col-span-4',
  5: 'col-span-12 md:col-span-5',
  6: 'col-span-12 md:col-span-6',
  7: 'col-span-12 md:col-span-7',
  8: 'col-span-12 md:col-span-8',
  9: 'col-span-12 md:col-span-9',
  10: 'col-span-12 md:col-span-10',
  11: 'col-span-12 md:col-span-11',
  12: 'col-span-12 md:col-span-12',
}
function colSpan(w: number) {
  return COL_SPAN[Math.max(1, Math.min(12, w))] ?? 'col-span-12'
}

async function load() {
  loading.value = true
  error.value = ''
  pageTree.value = null
  try {
    const res = await api.get<Tutorial>(`/tutorials/${tutorialId}`)
    tutorial.value = res.data
    if (!pinnedVersionId.value) {
      error.value = 'This tutorial has no version waiting for review.'
      return
    }
    const v = await api.get<{ page_tree: PageTree; version_number?: number }>(
      `/tutorials/${tutorialId}/versions/${pinnedVersionId.value}`,
    )
    pageTree.value = v.data.page_tree
    loadFontsIn(tutorial.value, pageTree.value)
    versionNumber.value = v.data.version_number ?? null
  } catch {
    error.value = 'Could not load the tutorial.'
  } finally {
    loading.value = false
  }
}

async function act(action: string) {
  const question = QUESTION[action]
  if (question) {
    const title = question.title.replace('{n}', String(versionNumber.value ?? ''))
    const message = `“${tutorial.value?.title}”. ${question.message}`
    if (!(await confirm({ ...question, title, message }))) return
  }
  acting.value = action
  message.value = ''
  try {
    await api.post(`/tutorials/${tutorialId}/${action}`)
    message.value = DONE[action] ?? 'Done.'
    await load()
  } catch (err: any) {
    message.value = apiErrorMessage(err) ?? `Could not ${action.replace('-', ' ')}.`
  } finally {
    acting.value = ''
  }
}

onMounted(load)
</script>

<template>
  <div class="min-h-screen bg-b-surface text-b-ink">
    <SiteNav />
    <!-- Stays in view, so the reviewer can decide at any point of the page -->
    <div class="sticky top-14 z-30 border-b border-b-border bg-b-card">
      <div class="mx-auto flex max-w-5xl flex-wrap items-center gap-x-4 gap-y-3 px-4 py-3 sm:px-6">
        <div class="min-w-0 flex-1 basis-60">
          <RouterLink to="/admin/tutorials" class="link text-[13px]">← Tutorials</RouterLink>
          <div class="mt-1 flex items-center gap-2.5">
            <h1 class="display max-sm:line-clamp-2 sm:truncate text-[20px] font-semibold leading-6">
              {{ tutorial?.title ?? 'Review' }}
            </h1>
            <StatusChip v-if="tutorial" :status="tutorial.status" />
          </div>
          <p v-if="tutorial && pinnedVersionId" class="mt-0.5 text-[13px] text-b-muted">
            Version {{ versionNumber ?? '…' }}, as submitted for review. Later drafts aren't shown.
          </p>
        </div>
        <div v-if="actions.length" class="flex flex-row-reverse gap-2">
          <button
            v-for="a in actions"
            :key="a.action"
            type="button"
            class="btn"
            :class="a.primary && 'btn-primary'"
            :disabled="!!acting || (a.primary && !pageTree)"
            @click="act(a.action)"
          >
            {{ acting === a.action ? '…' : a.label }}
          </button>
        </div>
        <p v-if="message" class="w-full text-[14px] font-medium" role="status">{{ message }}</p>
      </div>
    </div>

    <div v-if="loading" class="mx-auto max-w-4xl space-y-6 px-4 py-10 sm:px-6">
      <p class="sr-only" role="status">Loading…</p>
      <div class="skeleton h-9 w-3/5" />
      <div class="skeleton h-28" />
      <div class="skeleton h-64" />
    </div>
    <p v-else-if="error" class="px-4 py-20 text-center text-[15px] text-b-ink2">{{ error }}</p>

    <!-- The page as readers will see it (pages/tutorial/[slug].vue) -->
    <main
      v-else-if="pageTree && tutorial"
      class="tutorial-canvas page-content mx-auto px-4 py-10 sm:px-6"
      :style="{
        maxWidth: pageTree.canvas_max_width ?? '56rem',
        '--tutorial-heading-font': safeCssValue(tutorial.theme?.heading_font) ?? undefined,
        '--tutorial-body-font': safeCssValue(tutorial.theme?.body_font) ?? undefined,
      }"
    >
      <div class="grid grid-cols-12 gap-x-4 gap-y-8">
        <div v-for="block in blocks" :key="block.id" :class="colSpan(block.grid.w)">
          <ViewerBlock :block="block" :tutorial-id="tutorial.id" />
        </div>
      </div>
    </main>
  </div>
</template>
