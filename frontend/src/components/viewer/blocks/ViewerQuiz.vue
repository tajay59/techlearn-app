<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import api from '@/composables/useApi'
import type { AnyBlock } from '@/types/tutorial'

const props = defineProps<{ block: AnyBlock; tutorialId: string }>()
const router = useRouter()
const auth = useAuthStore()

interface Question {
  question_text: string
  options: { text: string; correct?: boolean }[]
  explanation?: string
}

// The store replaces a block's settings on each change, so read them each time.
const p = computed(() => props.block.props as Record<string, any>)
const questions = computed<Question[]>(() => p.value.questions ?? [])
const passScore = computed<number>(() => p.value.pass_score ?? 70)
const showAnswers = computed<boolean>(() => p.value.show_answers !== false)

const selected = ref<Record<number, number>>({})
const submitted = ref(false)
const score = ref(0)

const allAnswered = computed(() => questions.value.every((_, i) => selected.value[i] !== undefined))

function choose(qIdx: number, optIdx: number) {
  if (submitted.value) return
  selected.value[qIdx] = optIdx
}

// Anyone can answer and see their result: most readers never sign in
// (PRODUCT.md). Only a signed-in learner's score is saved.
function submit() {
  let correct = 0
  questions.value.forEach((q, i) => {
    const chosen = selected.value[i]
    if (chosen !== undefined && q.options[chosen]?.correct) correct++
  })
  score.value =
    questions.value.length > 0 ? Math.round((correct / questions.value.length) * 100) : 0
  submitted.value = true

  if (!auth.isAuthenticated) return
  api
    .post(`/progress/${props.tutorialId}/quiz`, {
      quiz_block_id: props.block.id,
      score: correct,
      max_score: questions.value.length,
      passed: score.value >= passScore.value,
    })
    .catch(() => {})
}

function retry() {
  selected.value = {}
  submitted.value = false
  score.value = 0
}

const passed = computed(() => score.value >= passScore.value)

function optionLook(qi: number, oi: number, correct: boolean): string {
  const chosen = selected.value[qi] === oi
  if (submitted.value && showAnswers.value) {
    if (correct) return 'border-st-success bg-st-success-tint'
    if (chosen) return 'border-st-danger bg-st-danger-tint'
    return 'border-b-border'
  }
  if (chosen) return 'border-brand bg-brand/8'
  return submitted.value ? 'border-b-border' : 'border-b-border2 hover:bg-b-surface'
}
</script>

<template>
  <div class="overflow-hidden rounded-brand border border-b-border bg-b-card">
    <!-- Header -->
    <div class="flex items-center gap-2 border-b border-b-border bg-b-surface px-4 py-2.5 sm:px-5">
      <AppIcon icon="quiz" size="18" class="text-b-muted" />
      <span class="text-[14px] font-semibold text-b-ink">{{ p.title || 'Quiz' }}</span>
      <span class="ml-auto shrink-0 font-mono text-[12px] text-b-muted"
        >{{ questions.length }} question{{ questions.length === 1 ? '' : 's' }}</span
      >
    </div>

    <!-- No questions -->
    <div v-if="questions.length === 0" class="px-5 py-8 text-center text-[14px] text-b-muted">
      No questions configured yet.
    </div>

    <!-- Questions -->
    <div v-else class="space-y-7 px-4 py-5 sm:px-5">
      <div
        v-for="(q, qi) in questions"
        :key="qi"
        role="group"
        :aria-labelledby="`${block.id}-q${qi}`"
      >
        <p
          :id="`${block.id}-q${qi}`"
          class="mb-3 max-w-(--reading-measure) text-[16px] font-semibold leading-snug text-b-ink"
        >
          {{ qi + 1 }}. {{ q.question_text }}
        </p>
        <div class="space-y-2">
          <button
            v-for="(opt, oi) in q.options"
            :key="oi"
            class="flex min-h-11 w-full items-center gap-3 rounded-brand border px-3.5 py-2 text-left text-[15px] text-b-ink transition-colors"
            :class="optionLook(qi, oi, !!opt.correct)"
            type="button"
            :aria-pressed="selected[qi] === oi"
            :disabled="submitted"
            @click="choose(qi, oi)"
          >
            <span
              class="grid size-4.5 shrink-0 place-items-center rounded-full border"
              :class="
                selected[qi] === oi ? 'border-brand bg-brand text-brand-on' : 'border-b-subtle'
              "
            >
              <AppIcon v-if="selected[qi] === oi" icon="check" size="14" />
            </span>
            <span class="min-w-0 flex-1">{{ opt.text }}</span>
            <!-- In words and with an icon: colour is never the only signal -->
            <span
              v-if="submitted && showAnswers && (opt.correct || selected[qi] === oi)"
              class="flex shrink-0 items-center gap-1 text-[13px] font-medium"
              :class="opt.correct ? 'text-st-success' : 'text-st-danger'"
            >
              <AppIcon :icon="opt.correct ? 'check_circle' : 'cancel'" size="16" />
              {{ opt.correct ? 'Correct' : 'Not quite' }}
            </span>
          </button>
        </div>
        <p
          v-if="submitted && showAnswers && q.explanation"
          class="mt-3 max-w-(--reading-measure) text-[15px] leading-relaxed text-b-ink2"
        >
          {{ q.explanation }}
        </p>
      </div>
    </div>

    <!-- Result -->
    <div
      v-if="submitted"
      class="flex flex-wrap items-center justify-between gap-3 border-t border-b-border px-4 py-3 sm:px-5"
      :class="passed ? 'bg-st-success-tint' : 'bg-st-danger-tint'"
    >
      <span
        class="flex items-center gap-2 text-[14px] font-semibold"
        :class="passed ? 'text-st-success' : 'text-st-danger'"
      >
        <AppIcon :icon="passed ? 'check_circle' : 'cancel'" size="18" />
        <span>{{ passed ? 'Passed' : 'Failed' }} — {{ score }}% (pass mark: {{ passScore }}%)</span>
      </span>
      <button v-if="p.retry !== false" type="button" class="btn btn-sm" @click="retry">
        Try again
      </button>
    </div>

    <!-- Submit: open to everyone; signing in only saves the score -->
    <div v-if="!submitted" class="px-4 pb-5 sm:px-5">
      <button
        type="button"
        :disabled="!allAnswered"
        class="btn btn-primary min-h-10"
        @click="submit"
      >
        Check answers
      </button>
      <p v-if="!auth.isAuthenticated" class="mt-3 text-[13px] text-b-muted">
        <RouterLink
          :to="{ path: '/login', query: { redirect: router.currentRoute.value.fullPath } }"
          class="link"
          >Sign in</RouterLink
        >
        to save your score.
      </p>
    </div>
  </div>
</template>
