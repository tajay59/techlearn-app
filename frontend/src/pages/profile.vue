<route lang="json">
{ "meta": { "requiresAuth": true } }
</route>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useFocusReturn } from '@/composables/useFocusReturn'
import SiteNav from '@/components/SiteNav.vue'
import TwoStepSettings from '@/components/account/TwoStepSettings.vue'
import { allPages } from '@/utils/paging'
import type { TutorialDifficulty } from '@/types/tutorial'

const router = useRouter()
const auth = useAuthStore()

interface ProgressDoc {
  id: string
  tutorial_id: string
  read_percentage: number
  completed: boolean
  completed_at: string | null
  started_at: string
  last_accessed: string
  time_spent_seconds: number
  last_block_id: string | null
  quiz_results: {
    quiz_block_id: string
    score: number
    max_score: number
    passed: boolean
    attempts: number
    last_attempt: string
  }[]
  /** Null when the tutorial isn't published any more. */
  tutorial: {
    slug: string
    title: string
    category: string
    difficulty: TutorialDifficulty | null
  } | null
}

const loading = ref(true)
const loadFailed = ref(false)
const cards = ref<ProgressDoc[]>([])
const sortKey = ref<'last_accessed' | 'read_percentage' | 'started_at'>('last_accessed')

async function load() {
  loading.value = true
  loadFailed.value = false
  try {
    cards.value = await allPages<ProgressDoc>('/progress')
  } catch {
    // Not the empty state: that would tell a learner their reading is lost.
    loadFailed.value = true
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  if (auth.isAuthenticated) load()
  else router.push('/login')
})

const sorted = computed(() => {
  return [...cards.value].sort((a, b) => {
    if (sortKey.value === 'read_percentage') return b.read_percentage - a.read_percentage
    const da = new Date(a[sortKey.value] ?? 0).getTime()
    const db = new Date(b[sortKey.value] ?? 0).getTime()
    return db - da
  })
})

// ── Sign out everywhere ──────────────────────────────────────────────────────
const askSignOut = ref(false)
useFocusReturn(askSignOut)
const signingOut = ref(false)
const signOutError = ref('')

async function signOutEverywhere() {
  signingOut.value = true
  signOutError.value = ''
  try {
    await auth.logoutEverywhere()
    router.push('/login')
  } catch {
    signOutError.value =
      'Signing out didn’t work. You are still signed in on every device; try again.'
  } finally {
    signingOut.value = false
  }
}

// ── Stats ────────────────────────────────────────────────────────────────────
const totalStarted = computed(() => cards.value.length)
const totalCompleted = computed(() => cards.value.filter(c => c.completed).length)
const totalSeconds = computed(() =>
  cards.value.reduce((s, c) => s + (c.time_spent_seconds ?? 0), 0),
)

function fmtTime(seconds: number): string {
  if (seconds < 60) return `${seconds}s`
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m`
  const h = Math.floor(seconds / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  return m ? `${h}h ${m}m` : `${h}h`
}

function fmtDate(iso?: string | null): string {
  if (!iso) return '—'
  return new Date(iso).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

function quizSummary(results: ProgressDoc['quiz_results']): string {
  if (!results?.length) return ''
  const passed = results.filter(r => r.passed).length
  return `${passed}/${results.length} quiz${results.length !== 1 ? 'zes' : ''} passed`
}
</script>

<template>
  <div class="min-h-screen bg-b-surface font-sans text-b-ink">
    <SiteNav />

    <!-- ── What was read ──────────────────────────────────────────────────── -->
    <header class="border-b border-b-border bg-b-card">
      <div class="mx-auto max-w-4xl px-4 py-6 sm:px-5 md:px-7 md:py-8">
        <h1 class="display text-[24px] font-semibold leading-[1.2] sm:text-[28px]">My Learning</h1>
        <p class="mt-1.5 text-[14px] text-b-muted">Track your progress across all tutorials</p>
        <div v-if="!loadFailed" class="mt-6 flex divide-x divide-b-border">
          <template v-if="!loading">
            <div class="min-w-0 pr-6 sm:pr-10">
              <p class="display text-[26px] font-semibold leading-none tabular-nums">
                {{ totalStarted }}
              </p>
              <p class="mt-2 text-[13px] text-b-muted">Started</p>
            </div>
            <div class="min-w-0 px-6 sm:px-10">
              <p class="display text-[26px] font-semibold leading-none tabular-nums">
                {{ totalCompleted }}
              </p>
              <p class="mt-2 text-[13px] text-b-muted">Completed</p>
            </div>
            <div class="min-w-0 pl-6 sm:pl-10">
              <p class="display text-[26px] font-semibold leading-none tabular-nums">
                {{ fmtTime(totalSeconds) }}
              </p>
              <p class="mt-2 text-[13px] text-b-muted">Time spent</p>
            </div>
          </template>
          <div v-else class="skeleton h-[53px] w-72 animate-pulse" aria-hidden="true" />
        </div>
      </div>
    </header>

    <div class="mx-auto max-w-4xl px-4 pt-8 pb-16 sm:px-5 md:px-7">
      <div
        v-if="!loading && cards.length"
        class="mb-3 flex flex-wrap items-center justify-between gap-3"
      >
        <p class="text-[14px] text-b-muted">
          {{ cards.length }} tutorial{{ cards.length !== 1 ? 's' : '' }}
        </p>
        <label class="flex items-center gap-2 text-[13px] text-b-muted">
          Sort by
          <select v-model="sortKey" class="field field-sm w-auto">
            <option value="last_accessed">Last accessed</option>
            <option value="read_percentage">Progress</option>
            <option value="started_at">Started</option>
          </select>
        </label>
      </div>

      <div
        v-if="loading"
        class="divide-y divide-b-border rounded-brand border border-b-border bg-b-card"
        aria-hidden="true"
      >
        <div v-for="n in 4" :key="n" class="px-4 py-5 sm:px-5">
          <div class="skeleton h-4 w-1/2 animate-pulse" />
          <div class="skeleton mt-3 h-3 w-1/3 animate-pulse" />
        </div>
      </div>

      <div
        v-else-if="loadFailed"
        role="alert"
        class="rounded-brand border border-b-border bg-b-card px-5 py-8"
      >
        <p class="text-[14px] font-semibold">
          Your progress couldn’t be loaded. It is still saved.
        </p>
        <button type="button" class="btn mt-5" @click="load">Try again</button>
      </div>

      <div
        v-else-if="!cards.length"
        class="rounded-brand border border-b-border bg-b-card px-5 py-8"
      >
        <p class="text-[14px] font-semibold">No tutorials started yet</p>
        <p class="mt-1 text-[14px] text-b-muted">Start reading to track your progress here.</p>
        <RouterLink to="/" class="btn mt-5">Browse tutorials</RouterLink>
      </div>

      <ul v-else class="divide-y divide-b-border rounded-brand border border-b-border bg-b-card">
        <li v-for="card in sorted" :key="card.id" class="px-4 py-4 sm:px-5">
          <div class="flex items-start justify-between gap-4">
            <div class="min-w-0">
              <RouterLink
                v-if="card.tutorial"
                :to="`/tutorial/${card.tutorial.slug}`"
                class="display text-[15px] font-semibold leading-snug text-b-ink no-underline underline-offset-2 hover:underline"
                >{{ card.tutorial.title }}</RouterLink
              >
              <p v-else class="text-[14px] font-medium text-b-muted">Tutorial unavailable</p>
              <p class="mt-1.5 flex flex-wrap gap-x-3 gap-y-1 font-mono text-[12px] text-b-muted">
                <span v-if="card.tutorial?.category" class="text-b-ink2">{{
                  card.tutorial.category
                }}</span>
                <span v-if="card.tutorial?.difficulty">{{ card.tutorial.difficulty }}</span>
                <span>Last read {{ fmtDate(card.last_accessed) }}</span>
                <span v-if="card.time_spent_seconds"
                  >{{ fmtTime(card.time_spent_seconds) }} spent</span
                >
                <span v-if="quizSummary(card.quiz_results)">{{
                  quizSummary(card.quiz_results)
                }}</span>
              </p>
            </div>
            <div class="flex shrink-0 items-center gap-3">
              <span
                v-if="card.completed"
                class="flex items-center gap-1 text-[13px] font-medium text-st-success"
              >
                <AppIcon icon="check_circle" size="16" />Done
              </span>
              <RouterLink
                v-if="card.tutorial"
                :to="`/tutorial/${card.tutorial.slug}`"
                class="btn btn-sm"
                >{{ card.completed ? 'Review' : 'Resume' }}</RouterLink
              >
            </div>
          </div>

          <div class="mt-4 h-1 overflow-hidden rounded-full bg-b-surface2" aria-hidden="true">
            <div
              class="h-full rounded-full"
              :class="card.completed ? 'bg-st-success' : 'bg-brand'"
              :style="{ width: `${card.read_percentage}%` }"
            />
          </div>
          <div
            class="mt-2 flex items-center justify-between gap-3 font-mono text-[12px] text-b-muted"
          >
            <span>{{ Math.round(card.read_percentage) }}% read</span>
            <span v-if="card.started_at">Started {{ fmtDate(card.started_at) }}</span>
          </div>

          <ul v-if="card.quiz_results?.length" class="mt-3 flex flex-wrap gap-1.5">
            <li
              v-for="qr in card.quiz_results"
              :key="qr.quiz_block_id"
              class="inline-flex items-center gap-1 rounded-chip px-2 py-0.5 font-mono text-[12px]"
              :class="
                qr.passed
                  ? 'bg-st-success-tint text-st-success'
                  : 'bg-st-danger-tint text-st-danger'
              "
            >
              <AppIcon :icon="qr.passed ? 'check' : 'close'" size="14" />
              <span class="sr-only">Quiz {{ qr.passed ? 'passed' : 'not passed' }}:</span>
              {{ qr.score }}/{{ qr.max_score }}
              <span v-if="qr.attempts > 1">({{ qr.attempts }}×)</span>
            </li>
          </ul>
        </li>
      </ul>

      <!-- ── The account ────────────────────────────────────────────────────── -->
      <div
        class="mt-12 divide-y divide-b-border rounded-brand border border-b-border bg-b-card px-4 sm:px-6"
      >
        <TwoStepSettings class="py-6" />
        <section class="py-6" aria-labelledby="sign-in-title">
          <h2 id="sign-in-title" class="display text-[20px] font-semibold leading-[1.3]">
            Sign-in
          </h2>
          <p class="mt-1.5 mb-4 max-w-prose text-[14px] leading-[1.55] text-b-muted">
            Lost a device, or used a shared computer? Sign out everywhere, this browser included.
            Other devices can stay signed in for up to 15 minutes.
          </p>
          <VBtn
            variant="outlined"
            class="!border-b-border2"
            @click="
              () => {
                signOutError = ''
                askSignOut = true
              }
            "
            >Sign out everywhere</VBtn
          >
        </section>
      </div>
    </div>

    <VDialog
      v-model="askSignOut"
      max-width="440"
      :persistent="signingOut"
      aria-labelledby="sign-out-title"
    >
      <VCard class="p-5">
        <h2 id="sign-out-title" class="display text-[17px] font-semibold leading-6 text-b-ink">
          Sign out everywhere?
        </h2>
        <VAlert v-if="signOutError" type="error" variant="tonal" density="compact" class="mt-3">{{
          signOutError
        }}</VAlert>
        <p class="mt-2 text-[14px] leading-[1.55] text-b-ink2">
          You’ll need your password to sign in again on each device. Save open work on them first.
        </p>
        <div class="mt-5 flex flex-wrap justify-end gap-2">
          <VBtn variant="text" :disabled="signingOut" @click="askSignOut = false">Cancel</VBtn>
          <VBtn color="error" :loading="signingOut" @click="signOutEverywhere"
            >Sign out everywhere</VBtn
          >
        </div>
      </VCard>
    </VDialog>
  </div>
</template>
