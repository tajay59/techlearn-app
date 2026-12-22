<script setup lang="ts">
// Invitation link from the e-mail that user-svc sends (PRD ACC-8, TAD RISK-24):
// /accept-invite?token=… The invited person sets a password and is signed in.
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from 'axios'
import { useAuthStore } from '@/stores/auth'
import SecondStepForm from '@/components/account/SecondStepForm.vue'
import type { SecondStep } from '@/types/secondFactor'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const token = typeof route.query.token === 'string' ? route.query.token : ''
const checking = ref(true)
const invalid = ref('')
const email = ref('')
const role = ref('')
const fullName = ref('')
const password = ref('')
const confirmPw = ref('')
const saving = ref(false)
const error = ref('')
const secondStep = ref<SecondStep | null>(null) // admins and editors set up an app first
const ended = ref('')

const INVALID_LINK =
  'This invitation link is invalid or has expired. Ask an administrator to send a new one.'

const passwordProblem = computed(() => {
  if (!password.value) return ''
  if (password.value.length < 8) return 'Use at least 8 characters.'
  if (new TextEncoder().encode(password.value).length > 72) return 'Use at most 72 bytes.'
  if (confirmPw.value && confirmPw.value !== password.value) return "The passwords don't match."
  return ''
})
const canSubmit = computed(
  () =>
    !saving.value &&
    password.value.length >= 8 &&
    password.value === confirmPw.value &&
    !passwordProblem.value,
)

onMounted(async () => {
  if (!token) {
    invalid.value = INVALID_LINK
    checking.value = false
    return
  }
  try {
    const res = await axios.post('/api/v1/auth/invite/check', { token })
    email.value = res.data.email
    role.value = res.data.role
    fullName.value = res.data.full_name ?? ''
  } catch (err: any) {
    invalid.value = err?.response?.data?.detail ?? INVALID_LINK
  } finally {
    checking.value = false
  }
})

async function enter() {
  await router.replace(
    role.value === 'student' || role.value === 'viewer' ? '/learn' : '/dashboard',
  )
}

/** The invitation is used by now, so the way on is the sign-in page. */
function endStep() {
  secondStep.value = null
  ended.value = 'Your password is set. Sign in with it to go on.'
}

async function submit() {
  if (!canSubmit.value) return
  saving.value = true
  error.value = ''
  try {
    secondStep.value = await auth.acceptInvite(
      token,
      password.value,
      fullName.value.trim() || undefined,
    )
    if (!secondStep.value) await enter()
  } catch (err: any) {
    const detail = err?.response?.data?.detail
    error.value = typeof detail === 'string' ? detail : 'Could not set your password. Try again.'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="min-h-screen bg-gray-100 flex items-center justify-center p-4">
    <main class="w-full max-w-md bg-white rounded-2xl shadow-xl border border-gray-100 p-8">
      <h1 v-if="!secondStep" class="text-2xl font-bold text-gray-900 mb-1">Join TechLearn</h1>

      <SecondStepForm v-if="secondStep" :step="secondStep" @done="enter" @restart="endStep" />

      <template v-else-if="ended">
        <p class="text-sm text-gray-700 mt-4" role="status">{{ ended }}</p>
        <RouterLink
          to="/login"
          class="inline-block mt-6 text-sm font-medium text-blue-700 hover:underline"
        >
          Go to sign-in
        </RouterLink>
      </template>

      <p v-else-if="checking" class="text-sm text-gray-500" role="status">
        Checking your invitation…
      </p>

      <template v-else-if="invalid">
        <p class="text-sm text-red-600 mt-4" role="alert">{{ invalid }}</p>
        <RouterLink
          to="/login"
          class="inline-block mt-6 text-sm font-medium text-blue-600 hover:underline"
        >
          Go to sign-in
        </RouterLink>
      </template>

      <form v-else class="mt-4 space-y-4" @submit.prevent="submit">
        <p class="text-sm text-gray-600">
          You were invited as <strong class="font-semibold">{{ role }}</strong> with
          <strong class="font-semibold break-all">{{ email }}</strong>. Choose a password to finish.
        </p>

        <label class="block">
          <span class="text-sm font-medium text-gray-700">Your name</span>
          <input
            v-model="fullName"
            type="text"
            autocomplete="name"
            maxlength="120"
            class="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </label>

        <label class="block">
          <span class="text-sm font-medium text-gray-700">Password</span>
          <input
            v-model="password"
            type="password"
            autocomplete="new-password"
            required
            minlength="8"
            class="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </label>

        <label class="block">
          <span class="text-sm font-medium text-gray-700">Repeat the password</span>
          <input
            v-model="confirmPw"
            type="password"
            autocomplete="new-password"
            required
            class="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </label>

        <p v-if="passwordProblem" class="text-xs text-red-600">{{ passwordProblem }}</p>
        <p v-if="error" class="text-sm text-red-600" role="alert">{{ error }}</p>

        <p class="text-xs text-gray-600">
          By joining you agree to the
          <RouterLink to="/terms" target="_blank" class="text-gray-900 underline"
            >Terms of Use</RouterLink
          >. The
          <RouterLink to="/privacy" target="_blank" class="text-gray-900 underline"
            >Privacy Policy</RouterLink
          >
          says what we store.
        </p>

        <button
          type="submit"
          :disabled="!canSubmit"
          class="w-full rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {{ saving ? 'Setting your password…' : 'Set password and sign in' }}
        </button>
      </form>
    </main>
  </div>
</template>
