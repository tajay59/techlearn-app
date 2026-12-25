<script setup lang="ts">
// Invitation link from the e-mail that user-svc sends (PRD ACC-8, TAD RISK-24):
// /accept-invite?token=… The invited person sets a password and is signed in.
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from 'axios'
import { useAuthStore } from '@/stores/auth'
import AccountField from '@/components/account/AccountField.vue'
import AccountPage from '@/components/account/AccountPage.vue'
import SecondStepForm from '@/components/account/SecondStepForm.vue'
import type { SecondStep } from '@/types/secondFactor'
import { apiErrorMessage } from '@/utils/apiError'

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
const mismatch = computed(() => passwordProblem.value.includes('match'))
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
    invalid.value = apiErrorMessage(err) ?? INVALID_LINK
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
    error.value = apiErrorMessage(err) ?? 'Could not set your password. Try again.'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <AccountPage :title="secondStep ? undefined : 'Join TechLearn'">
    <SecondStepForm v-if="secondStep" :step="secondStep" @done="enter" @restart="endStep" />

    <template v-else-if="ended">
      <p class="text-[14px] leading-[1.55] text-b-ink2" role="status">{{ ended }}</p>
      <VBtn to="/login" color="primary" size="large" block class="mt-6">Go to sign-in</VBtn>
    </template>

    <p v-else-if="checking" class="text-[14px] text-b-muted" role="status">
      Checking your invitation…
    </p>

    <template v-else-if="invalid">
      <p
        class="flex items-start gap-2 rounded-brand bg-st-danger-tint px-3.5 py-3 text-[14px] leading-[1.5] text-st-danger"
        role="alert"
      >
        <AppIcon icon="error" size="18" class="mt-px" />{{ invalid }}
      </p>
      <VBtn to="/login" variant="outlined" size="large" block class="mt-5 !border-b-border2"
        >Go to sign-in</VBtn
      >
    </template>

    <form v-else class="flex flex-col gap-5" @submit.prevent="submit">
      <p class="text-[14px] leading-[1.55] text-b-ink2">
        You were invited as <strong class="font-semibold text-b-ink">{{ role }}</strong> with
        <strong class="font-semibold text-b-ink [overflow-wrap:anywhere]">{{ email }}</strong>.
        Choose a password to finish.
      </p>
      <AccountField v-model="fullName" label="Your name" autocomplete="name" maxlength="120" />
      <AccountField
        v-model="password"
        label="Password"
        type="password"
        autocomplete="new-password"
        required
        minlength="8"
        :error="mismatch ? '' : passwordProblem"
      />
      <AccountField
        v-model="confirmPw"
        label="Repeat the password"
        type="password"
        autocomplete="new-password"
        required
        :error="mismatch ? passwordProblem : ''"
      />
      <p
        v-if="error"
        class="flex items-start gap-1.5 text-[14px] leading-[1.45] text-st-danger"
        role="alert"
      >
        <AppIcon icon="error" size="16" class="mt-0.5" />{{ error }}
      </p>
      <p class="border-t border-b-border pt-4 text-[13px] leading-[1.5] text-b-muted">
        By joining you agree to the
        <RouterLink to="/terms" target="_blank" class="link">Terms of Use</RouterLink>. The
        <RouterLink to="/privacy" target="_blank" class="link">Privacy Policy</RouterLink>
        says what we store.
      </p>
      <VBtn type="submit" color="primary" size="large" block :disabled="!canSubmit">
        {{ saving ? 'Setting your password…' : 'Set password and sign in' }}
      </VBtn>
    </form>
  </AccountPage>
</template>
