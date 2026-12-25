<route lang="json">
{ "meta": { "requiresAuth": true } }
</route>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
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
  <div class="min-h-screen bg-white">
    <!-- Header -->
    <div class="border-b border-gray-100">
      <div class="max-w-4xl mx-auto px-6 py-10">
        <div class="flex items-center gap-4 mb-8">
          <div class="w-14 h-14 rounded-full bg-blue-100 flex items-center justify-center">
            <AppIcon icon="person" class="text-2xl text-blue-600" />
          </div>
          <div>
            <h1 class="text-2xl font-bold text-gray-900">My Learning</h1>
            <p class="text-sm text-gray-400 mt-0.5">Track your progress across all tutorials</p>
          </div>
        </div>

        <!-- Stats row -->
        <div v-if="!loading && !loadFailed" class="grid grid-cols-3 gap-4">
          <div class="rounded-xl border border-gray-100 bg-gray-50 px-5 py-4">
            <p class="text-3xl font-bold text-gray-900">{{ totalStarted }}</p>
            <p class="text-xs text-gray-400 mt-1">Started</p>
          </div>
          <div class="rounded-xl border border-gray-100 bg-gray-50 px-5 py-4">
            <p class="text-3xl font-bold text-green-600">{{ totalCompleted }}</p>
            <p class="text-xs text-gray-400 mt-1">Completed</p>
          </div>
          <div class="rounded-xl border border-gray-100 bg-gray-50 px-5 py-4">
            <p class="text-3xl font-bold text-blue-600">{{ fmtTime(totalSeconds) }}</p>
            <p class="text-xs text-gray-400 mt-1">Time spent</p>
          </div>
        </div>
        <div v-else-if="loading" class="grid grid-cols-3 gap-4">
          <div
            v-for="n in 3"
            :key="n"
            class="rounded-xl border border-gray-100 bg-gray-50 px-5 py-4 h-20 animate-pulse"
          />
        </div>
      </div>
    </div>

    <!-- Content -->
    <div class="max-w-4xl mx-auto px-6 py-8">
      <!-- Sort -->
      <div v-if="!loading && cards.length" class="flex items-center justify-between mb-5">
        <p class="text-sm text-gray-500">
          {{ cards.length }} tutorial{{ cards.length !== 1 ? 's' : '' }}
        </p>
        <div class="flex items-center gap-2">
          <span class="text-xs text-gray-400">Sort by</span>
          <select
            v-model="sortKey"
            class="text-xs border border-gray-200 rounded-lg px-2 py-1.5 text-gray-700 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="last_accessed">Last accessed</option>
            <option value="read_percentage">Progress</option>
            <option value="started_at">Started</option>
          </select>
        </div>
      </div>

      <!-- Loading skeletons -->
      <div v-if="loading" class="space-y-3">
        <div v-for="n in 4" :key="n" class="rounded-xl border border-gray-100 p-5 animate-pulse">
          <div class="h-4 bg-gray-100 rounded w-1/2 mb-3" />
          <div class="h-2 bg-gray-100 rounded w-full mb-4" />
          <div class="h-3 bg-gray-100 rounded w-1/3" />
        </div>
      </div>

      <VAlert v-else-if="loadFailed" type="error" variant="tonal">
        Your progress couldn’t be loaded. It is still saved.
        <template #append>
          <VBtn variant="outlined" size="small" class="text-none" @click="load">Try again</VBtn>
        </template>
      </VAlert>

      <!-- Empty state -->
      <div v-else-if="!cards.length" class="text-center py-20">
        <AppIcon icon="menu_book" class="text-5xl text-gray-200 block mb-4" />
        <p class="text-gray-500 font-medium">No tutorials started yet</p>
        <p class="text-sm text-gray-400 mt-1 mb-6">Start reading to track your progress here.</p>
        <RouterLink
          to="/"
          class="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gray-900 text-white text-sm font-medium hover:bg-gray-700 transition-colors"
        >
          Browse tutorials
        </RouterLink>
      </div>

      <!-- Cards -->
      <div v-else class="space-y-3">
        <div
          v-for="card in sorted"
          :key="card.id"
          class="rounded-xl border border-gray-100 p-5 hover:border-gray-200 hover:shadow-sm transition-all"
        >
          <div class="flex items-start justify-between gap-4">
            <div class="flex-1 min-w-0">
              <!-- Title -->
              <RouterLink
                v-if="card.tutorial"
                :to="`/tutorial/${card.tutorial.slug}`"
                class="font-semibold text-gray-900 hover:text-blue-600 transition-colors text-sm block truncate"
              >
                {{ card.tutorial.title }}
              </RouterLink>
              <p v-else class="font-semibold text-gray-400 text-sm italic">Tutorial unavailable</p>

              <!-- Meta row -->
              <div class="flex flex-wrap items-center gap-x-4 gap-y-1 mt-1.5">
                <span
                  v-if="card.tutorial?.category"
                  class="text-xs px-2 py-0.5 rounded-full bg-blue-50 text-blue-700"
                  >{{ card.tutorial.category }}</span
                >
                <span
                  v-if="card.tutorial?.difficulty"
                  class="text-xs px-2 py-0.5 rounded-full"
                  :class="{
                    'bg-green-50 text-green-700': card.tutorial.difficulty === 'beginner',
                    'bg-yellow-50 text-yellow-700': card.tutorial.difficulty === 'intermediate',
                    'bg-red-50 text-red-700': card.tutorial.difficulty === 'advanced',
                  }"
                  >{{ card.tutorial.difficulty }}</span
                >
                <span class="text-xs text-gray-400"
                  >Last read {{ fmtDate(card.last_accessed) }}</span
                >
                <span v-if="card.time_spent_seconds" class="text-xs text-gray-400">
                  {{ fmtTime(card.time_spent_seconds) }} spent
                </span>
                <span v-if="quizSummary(card.quiz_results)" class="text-xs text-gray-400">
                  {{ quizSummary(card.quiz_results) }}
                </span>
              </div>
            </div>

            <!-- Right: status badge + resume -->
            <div class="flex items-center gap-2 shrink-0">
              <span
                v-if="card.completed"
                class="flex items-center gap-1 text-xs font-medium text-green-600 bg-green-50 px-2.5 py-1 rounded-full"
              >
                <AppIcon icon="check_circle" class="text-[13px]" />
                Done
              </span>
              <RouterLink
                v-if="card.tutorial"
                :to="`/tutorial/${card.tutorial.slug}`"
                class="text-xs font-medium px-3 py-1.5 rounded-lg border border-gray-200 text-gray-600 hover:bg-gray-50 transition-colors"
              >
                {{ card.completed ? 'Review' : 'Resume' }}
              </RouterLink>
            </div>
          </div>

          <!-- Progress bar -->
          <div class="mt-4">
            <div class="flex items-center justify-between mb-1">
              <span class="text-xs text-gray-400"
                >{{ Math.round(card.read_percentage) }}% read</span
              >
              <span v-if="card.started_at" class="text-xs text-gray-300"
                >Started {{ fmtDate(card.started_at) }}</span
              >
            </div>
            <div class="h-1.5 rounded-full bg-gray-100 overflow-hidden">
              <div
                class="h-full rounded-full transition-all duration-500"
                :class="card.completed ? 'bg-green-500' : 'bg-blue-500'"
                :style="{ width: `${card.read_percentage}%` }"
              />
            </div>
          </div>

          <!-- Quiz results detail (expanded) -->
          <div v-if="card.quiz_results?.length" class="mt-3 flex flex-wrap gap-1.5">
            <span
              v-for="qr in card.quiz_results"
              :key="qr.quiz_block_id"
              class="inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full"
              :class="qr.passed ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-600'"
            >
              <AppIcon :icon="qr.passed ? 'check' : 'close'" class="text-[11px]" />
              {{ qr.score }}/{{ qr.max_score }}
              <span v-if="qr.attempts > 1" class="opacity-60">({{ qr.attempts }}×)</span>
            </span>
          </div>
        </div>
      </div>

      <TwoStepSettings class="mt-10 pt-6 border-t border-gray-100" />

      <!-- Sign-in -->
      <section class="mt-8 pt-6 border-t border-gray-100" aria-labelledby="sign-in-title">
        <h2 id="sign-in-title" class="font-semibold text-gray-900">Sign-in</h2>
        <p class="text-sm text-gray-600 mt-1 mb-4 max-w-prose">
          Lost a device, or used a shared computer? Sign out everywhere, this browser included.
          Other devices can stay signed in for up to 15 minutes.
        </p>
        <VBtn
          variant="outlined"
          class="text-none"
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

    <VDialog
      v-model="askSignOut"
      max-width="440"
      :persistent="signingOut"
      aria-labelledby="sign-out-title"
    >
      <VCard rounded="lg">
        <VCardTitle id="sign-out-title" class="pt-5 px-6">Sign out everywhere?</VCardTitle>
        <VCardText class="px-6 pt-2 pb-4">
          <VAlert
            v-if="signOutError"
            type="error"
            color="#b91c1c"
            variant="tonal"
            density="compact"
            class="mb-4"
            >{{ signOutError }}</VAlert
          >
          You’ll need your password to sign in again on each device. Save open work on them first.
        </VCardText>
        <VCardActions class="px-6 pb-5">
          <VSpacer />
          <VBtn variant="text" class="text-none" :disabled="signingOut" @click="askSignOut = false"
            >Cancel</VBtn
          >
          <VBtn
            color="#b91c1c"
            variant="flat"
            class="text-none"
            :loading="signingOut"
            @click="signOutEverywhere"
            >Sign out everywhere</VBtn
          >
        </VCardActions>
      </VCard>
    </VDialog>
  </div>
</template>

<style scoped>
@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}
.animate-pulse {
  animation: pulse 1.5s ease-in-out infinite;
}
</style>
