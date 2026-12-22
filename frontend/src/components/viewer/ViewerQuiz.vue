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
}

const p = props.block.props as Record<string, any>
const questions: Question[] = p.questions ?? []
const passScore: number = p.pass_score ?? 70

const selected = ref<Record<number, number>>({}) // qIndex → optionIndex
const submitted = ref(false)
const score = ref(0)

const allAnswered = computed(() => questions.every((_, i) => selected.value[i] !== undefined))

function choose(qIdx: number, optIdx: number) {
  if (submitted.value) return
  selected.value[qIdx] = optIdx
}

function submit() {
  if (!auth.isAuthenticated) {
    router.push({ path: '/login', query: { redirect: router.currentRoute.value.fullPath } })
    return
  }
  let correct = 0
  questions.forEach((q, i) => {
    const chosen = selected.value[i]
    if (chosen !== undefined && q.options[chosen]?.correct) correct++
  })
  score.value = questions.length > 0 ? Math.round((correct / questions.length) * 100) : 0
  submitted.value = true

  // Persist to API
  api
    .post(`/progress/${props.tutorialId}/quiz`, {
      quiz_block_id: props.block.id,
      score: correct,
      max_score: questions.length,
      passed: score.value >= passScore,
    })
    .catch(() => {})
}

function retry() {
  selected.value = {}
  submitted.value = false
  score.value = 0
}

const passed = computed(() => score.value >= passScore)
</script>

<template>
  <div class="rounded-2xl border border-gray-200 overflow-hidden">
    <!-- Header -->
    <div
      class="px-6 py-4 border-b border-gray-100 flex items-center gap-2"
      style="background: var(--surface)"
    >
      <AppIcon icon="quiz" class="text-[20px] text-gray-500" />
      <span class="font-semibold text-gray-900 text-sm">Quiz</span>
      <span class="ml-auto text-xs text-gray-400"
        >{{ questions.length }} question{{ questions.length === 1 ? '' : 's' }}</span
      >
    </div>

    <!-- No questions -->
    <div v-if="questions.length === 0" class="px-6 py-8 text-center text-gray-400 text-sm">
      No questions configured yet.
    </div>

    <!-- Questions -->
    <div v-else class="px-6 py-5 space-y-6">
      <div v-for="(q, qi) in questions" :key="qi">
        <p class="font-medium text-gray-900 text-sm mb-3">{{ qi + 1 }}. {{ q.question_text }}</p>
        <div class="space-y-2">
          <button
            v-for="(opt, oi) in q.options"
            :key="oi"
            class="w-full text-left px-4 py-2.5 rounded-xl border text-sm transition-all"
            :class="[
              selected[qi] === oi && !submitted ? 'border-blue-400 bg-blue-50 text-blue-900' : '',
              submitted && opt.correct ? 'border-green-400 bg-green-50 text-green-900' : '',
              submitted && selected[qi] === oi && !opt.correct
                ? 'border-red-300 bg-red-50 text-red-800'
                : '',
              !submitted && selected[qi] !== oi
                ? 'border-gray-200 hover:border-gray-300 hover:bg-gray-50 text-gray-700'
                : '',
            ]"
            :disabled="submitted"
            @click="choose(qi, oi)"
          >
            <span class="flex items-center gap-2">
              <span
                class="w-4 h-4 rounded-full border shrink-0 flex items-center justify-center text-[10px]"
                :class="
                  selected[qi] === oi ? 'border-blue-500 bg-blue-500 text-white' : 'border-gray-300'
                "
                >{{ selected[qi] === oi ? '✓' : '' }}</span
              >
              {{ opt.text }}
            </span>
          </button>
        </div>
      </div>
    </div>

    <!-- Result -->
    <div
      v-if="submitted"
      class="px-6 py-4 border-t text-sm flex items-center justify-between"
      :class="passed ? 'bg-green-50 border-green-100' : 'bg-red-50 border-red-100'"
    >
      <span :class="passed ? 'text-green-700' : 'text-red-700'" class="font-medium">
        {{ passed ? '✓ Passed' : '✗ Failed' }} — {{ score }}% (pass mark: {{ passScore }}%)
      </span>
      <button
        v-if="p.retry !== false"
        class="text-xs text-gray-500 hover:text-gray-800 underline transition-colors"
        @click="retry"
      >
        Try again
      </button>
    </div>

    <!-- Submit / login gate -->
    <div v-if="!submitted" class="px-6 pb-5">
      <button
        v-if="auth.isAuthenticated"
        :disabled="!allAnswered"
        class="w-full py-2.5 rounded-xl text-sm font-medium transition-colors"
        :class="
          allAnswered
            ? 'bg-gray-900 text-white hover:bg-gray-700'
            : 'bg-gray-100 text-gray-400 cursor-not-allowed'
        "
        @click="submit"
      >
        Submit answers
      </button>
      <button
        v-else
        class="w-full py-2.5 rounded-xl text-sm font-medium border border-gray-200 text-gray-600 hover:bg-gray-50 transition-colors flex items-center justify-center gap-2"
        @click="
          router.push({ path: '/login', query: { redirect: router.currentRoute.value.fullPath } })
        "
      >
        <AppIcon icon="login" class="text-[16px]" />
        Log in to participate
      </button>
    </div>
  </div>
</template>
