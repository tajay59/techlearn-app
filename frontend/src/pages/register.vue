<script setup lang="ts">
import { ref, computed, onUnmounted, nextTick } from 'vue'
import { useToast } from '@/composables/useToast'
import { useForm } from 'vee-validate'
import { toTypedSchema } from '@vee-validate/zod'
import { z } from 'zod'
import api from '@/composables/useApi'
import { useAuthStore } from '@/stores/auth'
import { apiErrorMessage } from '@/utils/apiError'
import AccountField from '@/components/account/AccountField.vue'
import AccountPage from '@/components/account/AccountPage.vue'
import CodeBoxes from '@/components/account/CodeBoxes.vue'

type Step = 'details' | 'otp' | 'done'

const toast = useToast()
const auth = useAuthStore()

// ── Step state ──────────────────────────────────────────────────────────────
const step = ref<Step>('details')
const pendingEmail = ref('')
const countdown = ref(0)
let countdownId: ReturnType<typeof setInterval> | null = null

// ── OTP state ───────────────────────────────────────────────────────────────
const otpDigits = ref<string[]>(Array(8).fill(''))
const codeBoxes = ref<InstanceType<typeof CodeBoxes> | null>(null)
const otpLoading = ref(false)
const resendCooldown = ref(0)
let resendId: ReturnType<typeof setInterval> | null = null

// ── Step 1: vee-validate form ────────────────────────────────────────────────
const schema = toTypedSchema(
  z
    .object({
      username: z
        .string()
        .min(2, 'At least 2 characters')
        .max(30)
        .regex(/^[a-zA-Z0-9_]+$/, 'Letters, numbers and underscores only'),
      email: z.string().email('Enter a valid email'),
      password: z
        .string()
        .min(8, 'At least 8 characters')
        .regex(/[A-Z]/, 'At least one uppercase letter')
        .regex(/[~`!@#$%^&*()\-_+=[\]{};':"\\|,.<>/?]/, 'At least one special character'),
      confirm: z.string(),
      // 16 or older to sign up ; no date of birth is asked.
      ageConfirmed: z
        .boolean()
        .refine(v => v === true, 'You must be 16 or older to create an account'),
    })
    .refine(d => d.password === d.confirm, {
      message: 'Passwords do not match',
      path: ['confirm'],
    }),
)

const { handleSubmit, defineField, errors, isSubmitting } = useForm({
  validationSchema: schema,
  // Empty, not undefined: an untouched field then gets its own message.
  initialValues: { username: '', email: '', password: '', confirm: '', ageConfirmed: false },
})
const [username, usernameAttrs] = defineField('username')
const [email, emailAttrs] = defineField('email')
const [password, passwordAttrs] = defineField('password')
const [confirm, confirmAttrs] = defineField('confirm')
const [ageConfirmed, ageConfirmedAttrs] = defineField('ageConfirmed')

const submitState = ref<'idle' | 'loading'>('idle')

// ── Step 1 submit ────────────────────────────────────────────────────────────
const onSubmit = handleSubmit(async values => {
  submitState.value = 'loading'
  try {
    const res = await api.post('/auth/register/pre', {
      username: values.username,
      email: values.email,
      password: values.password,
      age_confirmed: values.ageConfirmed,
    })
    pendingEmail.value = values.email
    startCountdown(res.data.ttl ?? 300)
    toast.add({
      severity: 'info',
      summary: 'Code sent',
      detail: `Check ${values.email} for your code`,
      life: 4000,
    })
    goToStep('otp')
    submitState.value = 'idle'
  } catch (err: any) {
    submitState.value = 'idle'
    const httpStatus = err?.response?.status
    const detail =
      httpStatus === 403
        ? 'Registration is currently closed.'
        : httpStatus === 409
          ? 'That username is taken. Choose another.'
          : (apiErrorMessage(err) ?? 'Registration failed')
    toast.add({ severity: 'error', summary: 'Error', detail, life: 5000 })
  }
})

// ── Countdown timer ──────────────────────────────────────────────────────────
function startCountdown(seconds: number) {
  if (countdownId) clearInterval(countdownId)
  countdown.value = seconds
  countdownId = setInterval(() => {
    if (countdown.value <= 0) {
      clearInterval(countdownId!)
      return
    }
    countdown.value--
  }, 1000)
}

const countdownDisplay = computed(() =>
  [Math.floor(countdown.value / 60), countdown.value % 60]
    .map(n => String(n).padStart(2, '0'))
    .join(':'),
)

// ── OTP submit ───────────────────────────────────────────────────────────────
async function submitOtp() {
  if (otpLoading.value) return
  const otp = otpDigits.value.join('')
  if (otp.length < 8) return

  otpLoading.value = true
  try {
    const res = await api.post('/auth/register/verify', {
      email: pendingEmail.value,
      otp,
    })
    await auth.signedIn(res.data)
    goToStep('done')
  } catch (err: any) {
    const detail = apiErrorMessage(err) ?? 'Invalid code'
    toast.add({ severity: 'error', summary: 'Verification failed', detail, life: 4000 })
    otpDigits.value = Array(8).fill('')
    codeBoxes.value?.focus()
  } finally {
    otpLoading.value = false
  }
}

// ── Resend OTP ────────────────────────────────────────────────────────────────
async function resendOtp() {
  if (resendCooldown.value > 0) return
  try {
    const res = await api.post('/auth/register/pre', {
      username: username.value,
      email: pendingEmail.value,
      password: password.value,
      age_confirmed: true, // confirmed in step 1
    })
    startCountdown(res.data.ttl ?? 300)
    toast.add({
      severity: 'info',
      summary: 'Code resent',
      detail: `New code sent to ${pendingEmail.value}`,
      life: 3000,
    })
    resendCooldown.value = 60
    if (resendId) clearInterval(resendId)
    resendId = setInterval(() => {
      if (resendCooldown.value <= 0) {
        clearInterval(resendId!)
        return
      }
      resendCooldown.value--
    }, 1000)
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'Error',
      detail: apiErrorMessage(err) ?? 'Could not resend',
      life: 4000,
    })
  }
}

// ── Steps ─────────────────────────────────────────────────────────────────────
const STEPS: Step[] = ['details', 'otp', 'done']
const stepNumber = computed(() => STEPS.indexOf(step.value) + 1)

function goToStep(s: Step) {
  step.value = s
  if (s === 'otp') nextTick(() => codeBoxes.value?.focus())
}

function backToDetails() {
  step.value = 'details'
  otpDigits.value = Array(8).fill('')
}

onUnmounted(() => {
  if (countdownId) clearInterval(countdownId)
  if (resendId) clearInterval(resendId)
})
</script>

<template>
  <AccountPage
    :title="
      step === 'details'
        ? 'Create your account'
        : step === 'otp'
          ? 'Verify your email'
          : 'Account created!'
    "
  >
    <template #before>
      <!-- Where in the three steps this is -->
      <div class="mb-5 flex items-center gap-3">
        <div class="flex flex-1 gap-1" aria-hidden="true">
          <span
            v-for="n in STEPS.length"
            :key="n"
            class="h-1 flex-1 rounded-full"
            :class="n <= stepNumber ? 'bg-brand' : 'bg-b-surface2'"
          />
        </div>
        <p class="font-mono text-[12px] text-b-muted">
          step {{ stepNumber }} of {{ STEPS.length }}
        </p>
      </div>
    </template>

    <template #lead>
      <template v-if="step === 'details'">Join the TechLearn community.</template>
      <template v-else-if="step === 'otp'">
        Enter the 8-digit code sent to
        <strong class="font-semibold text-b-ink [overflow-wrap:anywhere]">{{
          pendingEmail
        }}</strong>
      </template>
      <template v-else>You're verified and logged in. Start exploring tutorials.</template>
    </template>

    <!-- ── Details ────────────────────────────────────────────────────────── -->
    <form
      v-if="step === 'details'"
      class="flex flex-col gap-4"
      novalidate
      @submit.prevent="onSubmit"
    >
      <AccountField
        id="username"
        v-model="username"
        v-bind="usernameAttrs"
        label="Username"
        placeholder="jane_doe"
        autocomplete="username"
        :error="errors.username"
      />
      <AccountField
        id="reg-email"
        v-model="email"
        v-bind="emailAttrs"
        label="Email"
        type="email"
        placeholder="jane@example.com"
        autocomplete="email"
        :error="errors.email"
      />
      <AccountField
        id="reg-password"
        v-model="password"
        v-bind="passwordAttrs"
        label="Password"
        type="password"
        placeholder="At least 8 characters"
        autocomplete="new-password"
        :error="errors.password"
      />
      <AccountField
        id="reg-confirm"
        v-model="confirm"
        v-bind="confirmAttrs"
        label="Confirm password"
        type="password"
        autocomplete="new-password"
        :error="errors.confirm"
      />

      <div class="mt-1">
        <label
          class="flex min-h-6 cursor-pointer items-center gap-2.5 text-[14px] text-b-ink"
          for="reg-age"
        >
          <input
            id="reg-age"
            v-model="ageConfirmed"
            v-bind="ageConfirmedAttrs"
            type="checkbox"
            class="size-[18px] shrink-0 accent-brand"
            :aria-invalid="errors.ageConfirmed ? 'true' : undefined"
            aria-describedby="reg-age-help"
          />
          I am 16 or older
        </label>
        <small
          id="reg-age-help"
          class="mt-1 flex items-start gap-1.5 pl-7 text-[13px] leading-[1.45]"
          :class="errors.ageConfirmed ? 'text-st-danger' : 'text-b-muted'"
        >
          <AppIcon v-if="errors.ageConfirmed" icon="error" size="16" class="mt-px" />{{
            errors.ageConfirmed ??
            'Younger learners join by invitation from their school or course.'
          }}
        </small>
      </div>

      <!-- The terms open in a new tab, so what was typed stays -->
      <p class="border-t border-b-border pt-4 text-[13px] leading-[1.5] text-b-muted">
        By creating an account you agree to the
        <RouterLink to="/terms" target="_blank" class="link">Terms of Use</RouterLink>. The
        <RouterLink to="/privacy" target="_blank" class="link">Privacy Policy</RouterLink>
        says what we store.
      </p>
      <VBtn type="submit" color="primary" size="large" block :disabled="isSubmitting">
        <AppIcon
          v-if="submitState === 'loading'"
          icon="progress_activity"
          size="18"
          class="mr-2 animate-spin"
        />
        {{ submitState === 'loading' ? 'Sending code…' : 'Continue' }}
      </VBtn>
    </form>

    <!-- ── The e-mailed code ──────────────────────────────────────────────── -->
    <template v-else-if="step === 'otp'">
      <CodeBoxes ref="codeBoxes" v-model="otpDigits" :disabled="otpLoading" @complete="submitOtp" />
      <div class="mt-4 flex min-h-6 items-center justify-between gap-3 text-[13px]">
        <p
          class="font-medium tabular-nums"
          :class="
            countdown > 60 ? 'text-b-muted' : countdown > 0 ? 'text-st-warning' : 'text-st-danger'
          "
        >
          {{ countdown > 0 ? `Code expires in ${countdownDisplay}` : 'Code expired' }}
        </p>
        <button
          type="button"
          class="link tabular-nums"
          :disabled="resendCooldown > 0"
          @click="resendOtp"
        >
          {{ resendCooldown > 0 ? `Resend in ${resendCooldown}s` : 'Resend code' }}
        </button>
      </div>
      <p
        v-if="otpLoading"
        role="status"
        class="mt-4 flex items-center gap-2 text-[14px] text-b-ink2"
      >
        <AppIcon icon="progress_activity" size="18" class="animate-spin" />Checking the code…
      </p>
    </template>

    <!-- ── Done ───────────────────────────────────────────────────────────── -->
    <VBtn v-else to="/" color="primary" size="large" block>Go to dashboard</VBtn>

    <template v-if="step !== 'done'" #footer>
      <template v-if="step === 'details'">
        Already have an account?
        <RouterLink to="/login" class="link">Sign in</RouterLink>
      </template>
      <button v-else type="button" class="link" @click="backToDetails">← Back to details</button>
    </template>
  </AccountPage>
</template>
