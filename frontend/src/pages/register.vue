<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { useToast } from 'primevue/usetoast'
import { useForm } from 'vee-validate'
import { toTypedSchema } from '@vee-validate/zod'
import { z } from 'zod'
import { gsap } from 'gsap'
import api from '@/composables/useApi'
import { useAuthStore } from '@/stores/auth'
import InputText from 'primevue/inputtext'
import { apiErrorMessage } from '@/utils/apiError'

type Step = 'details' | 'otp' | 'done'

const toast = useToast()
const auth = useAuthStore()

// ── Step state ──────────────────────────────────────────────────────────────
const step = ref<Step>('details')
const pendingEmail = ref('')
const countdown = ref(0)
let countdownId: ReturnType<typeof setInterval> | null = null

// ── Refs ────────────────────────────────────────────────────────────────────
const card = ref<HTMLElement | null>(null)
const formEl = ref<HTMLElement | null>(null)
const heroHeading = ref<HTMLElement | null>(null)
const heroBody = ref<HTMLElement | null>(null)
const featureTags = ref<HTMLElement | null>(null)
const otpInputs = ref<HTMLInputElement[]>([])

// ── OTP state ───────────────────────────────────────────────────────────────
const otpDigits = ref<string[]>(Array(8).fill(''))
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
      // 16 or older to sign up (Security model SD-12); no date of birth is asked.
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
  initialValues: { ageConfirmed: false },
})
const [username, usernameAttrs] = defineField('username')
const [email, emailAttrs] = defineField('email')
const [password, passwordAttrs] = defineField('password')
const [confirm, confirmAttrs] = defineField('confirm')
const [ageConfirmed, ageConfirmedAttrs] = defineField('ageConfirmed')

const showPassword = ref(false)
const showConfirm = ref(false)
const submitState = ref<'idle' | 'loading' | 'error'>('idle')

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
    submitState.value = 'error'
    const httpStatus = err?.response?.status
    const detail =
      httpStatus === 403
        ? 'Registration is currently closed.'
        : httpStatus === 409
          ? 'That username is taken. Choose another.'
          : (apiErrorMessage(err) ?? 'Registration failed')
    toast.add({ severity: 'error', summary: 'Error', detail, life: 5000 })
    gsap.to(formEl.value, {
      keyframes: { x: [-10, 10, -7, 7, -4, 4, 0] },
      duration: 0.45,
      ease: 'power2.out',
      onComplete: () => {
        submitState.value = 'idle'
      },
    })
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

const countdownDisplay = () => {
  const m = Math.floor(countdown.value / 60)
  const s = countdown.value % 60
  return `${m < 10 ? '0' + m : m}:${s < 10 ? '0' + s : s}`
}

// ── OTP input handlers ───────────────────────────────────────────────────────
function onOtpInput(index: number, e: Event) {
  const val = (e.target as HTMLInputElement).value.replace(/\D/g, '')
  otpDigits.value[index] = val.slice(-1)
  if (val && index < 7) nextTick(() => otpInputs.value[index + 1]?.focus())
  if (otpDigits.value.every(d => d !== '') && otpDigits.value.join('').length === 8) {
    submitOtp()
  }
}

function onOtpKeydown(index: number, e: KeyboardEvent) {
  if (e.key === 'Backspace' && !otpDigits.value[index] && index > 0) {
    nextTick(() => otpInputs.value[index - 1]?.focus())
  }
}

function onOtpPaste(e: ClipboardEvent) {
  e.preventDefault()
  const text = e.clipboardData?.getData('text') ?? ''
  const digits = text.replace(/\D/g, '').slice(0, 8).split('')
  digits.forEach((d, i) => {
    otpDigits.value[i] = d
  })
  nextTick(() => {
    const next = digits.length < 8 ? digits.length : 7
    otpInputs.value[next]?.focus()
    if (digits.length === 8) submitOtp()
  })
}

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
    nextTick(() => otpInputs.value[0]?.focus())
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

// ── Step transition ───────────────────────────────────────────────────────────
function goToStep(s: Step) {
  step.value = s
  nextTick(() => {
    if (s === 'otp') otpInputs.value[0]?.focus()
  })
}

// ── Entrance animation ────────────────────────────────────────────────────────
onMounted(async () => {
  await nextTick()
  gsap.from(card.value, { scale: 0.97, opacity: 0, duration: 0.6, ease: 'expo.out' })
  const fields = formEl.value?.querySelectorAll('.form-field') ?? []
  gsap.from(fields, {
    y: 16,
    opacity: 0,
    duration: 0.4,
    stagger: 0.06,
    ease: 'power2.out',
    delay: 0.2,
  })
  gsap.from(heroHeading.value, { y: 30, opacity: 0, duration: 0.7, ease: 'power3.out', delay: 0.3 })
  gsap.from(heroBody.value, { y: 20, opacity: 0, duration: 0.6, ease: 'power3.out', delay: 0.5 })
  gsap.from(featureTags.value?.querySelectorAll('.tag') ?? [], {
    y: 12,
    opacity: 0,
    duration: 0.4,
    stagger: 0.1,
    ease: 'power2.out',
    delay: 0.65,
  })
})
</script>

<template>
  <div class="fixed inset-0 bg-gray-100 flex items-center justify-center p-4 lg:p-8 font-sans">
    <main
      ref="card"
      class="w-full max-w-6xl h-[90vh] min-h-[640px] bg-white rounded-[2rem] shadow-2xl overflow-hidden flex flex-col lg:flex-row border border-gray-100"
    >
      <!-- ── Left panel ────────────────────────────────────────────────── -->
      <div class="w-full lg:w-1/2 h-full flex flex-col p-6 lg:p-10 overflow-y-auto">
        <!-- Top bar -->
        <div class="flex justify-between items-center mb-auto">
          <RouterLink
            to="/"
            class="w-10 h-10 rounded-full bg-white shadow-sm border border-gray-100 flex items-center justify-center text-gray-600 hover:bg-gray-50 transition-colors"
          >
            <svg class="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
              <path
                clip-rule="evenodd"
                fill-rule="evenodd"
                d="M12.707 5.293a1 1 0 010 1.414L9.414 10l3.293 3.293a1 1 0 01-1.414 1.414l-4-4a1 1 0 010-1.414l4-4a1 1 0 011.414 0z"
              />
            </svg>
          </RouterLink>
          <div
            class="flex items-center gap-2 bg-white px-4 py-2 rounded-full shadow-sm border border-gray-100"
          >
            <div class="w-5 h-5 bg-blue-500 rounded-full flex items-center justify-center">
              <svg class="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  d="M13 10V3L4 14h7v7l9-11h-7z"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                />
              </svg>
            </div>
            <span class="text-sm font-medium text-gray-700">TechLearn Network</span>
          </div>
        </div>

        <!-- Form container -->
        <div
          ref="formEl"
          class="max-w-sm w-full mx-auto flex flex-col justify-center flex-grow py-6"
        >
          <!-- ── STEP INDICATOR ── -->
          <div class="flex items-center gap-2 mb-8 form-field">
            <div
              v-for="(s, i) in ['details', 'otp', 'done'] as const"
              :key="s"
              class="flex items-center gap-2"
            >
              <div
                :class="[
                  'w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold transition-all duration-300',
                  step === s
                    ? 'bg-gray-900 text-white'
                    : ['details', 'otp', 'done'].indexOf(step) > i
                      ? 'bg-green-500 text-white'
                      : 'bg-gray-100 text-gray-400',
                ]"
              >
                <AppIcon
                  v-if="['details', 'otp', 'done'].indexOf(step) > i"
                  icon="check"
                  size="14"
                />
                <span v-else>{{ i + 1 }}</span>
              </div>
              <div
                v-if="i < 2"
                class="w-8 h-px"
                :class="
                  ['details', 'otp', 'done'].indexOf(step) > i ? 'bg-green-400' : 'bg-gray-200'
                "
              />
            </div>
          </div>

          <!-- ══ STEP 1: DETAILS ══ -->
          <template v-if="step === 'details'">
            <!-- Logo + heading -->
            <div class="text-center mb-6 form-field">
              <div
                class="w-14 h-14 bg-gray-900 rounded-2xl mx-auto mb-4 flex items-center justify-center shadow-lg"
              >
                <svg
                  class="w-7 h-7 text-white"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                  />
                </svg>
              </div>
              <h1 class="text-2xl font-bold text-gray-900 mb-1">Create your account</h1>
              <p class="text-gray-500 text-sm">Join the TechLearn community.</p>
            </div>

            <!-- Register / Login toggle -->
            <div class="bg-gray-100 p-1 rounded-full flex max-w-[240px] mx-auto mb-6 form-field">
              <span
                class="flex-1 py-2 px-4 text-sm font-semibold bg-gray-900 text-white rounded-full text-center shadow-sm select-none"
              >
                Register
              </span>
              <RouterLink
                to="/login"
                class="flex-1 py-2 px-4 text-sm font-medium text-gray-500 hover:text-gray-900 rounded-full text-center transition-all"
                >Login</RouterLink
              >
            </div>

            <form class="space-y-3" novalidate @submit.prevent="onSubmit">
              <!-- Username -->
              <div class="form-field relative">
                <label class="floating-label" for="username">Username</label>
                <InputText
                  id="username"
                  v-model="username"
                  v-bind="usernameAttrs"
                  placeholder="jane_doe"
                  :invalid="!!errors.username"
                  autocomplete="username"
                  class="w-full stitch-input"
                />
                <small
                  v-if="errors.username"
                  class="mt-1 text-red-500 text-xs flex items-center gap-1"
                >
                  <AppIcon icon="error" class="text-[13px]" />{{ errors.username }}
                </small>
              </div>

              <!-- Email -->
              <div class="form-field relative">
                <label class="floating-label" for="reg-email">Email</label>
                <InputText
                  id="reg-email"
                  v-model="email"
                  v-bind="emailAttrs"
                  type="email"
                  placeholder="jane@example.com"
                  :invalid="!!errors.email"
                  autocomplete="email"
                  class="w-full stitch-input"
                />
                <small
                  v-if="errors.email"
                  class="mt-1 text-red-500 text-xs flex items-center gap-1"
                >
                  <AppIcon icon="error" class="text-[13px]" />{{ errors.email }}
                </small>
              </div>

              <!-- Password -->
              <div class="form-field relative">
                <label class="floating-label" for="reg-password">Password</label>
                <div class="relative">
                  <InputText
                    id="reg-password"
                    v-model="password"
                    v-bind="passwordAttrs"
                    :type="showPassword ? 'text' : 'password'"
                    placeholder="At least 8 characters"
                    :invalid="!!errors.password"
                    autocomplete="new-password"
                    class="w-full stitch-input !pr-10"
                  />
                  <button
                    type="button"
                    class="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600 transition-colors"
                    @click="showPassword = !showPassword"
                  >
                    <AppIcon
                      :icon="showPassword ? 'visibility_off' : 'visibility'"
                      class="text-[20px]"
                    />
                  </button>
                </div>
                <small
                  v-if="errors.password"
                  class="mt-1 text-red-500 text-xs flex items-center gap-1"
                >
                  <AppIcon icon="error" class="text-[13px]" />{{ errors.password }}
                </small>
              </div>

              <!-- Confirm password -->
              <div class="form-field relative">
                <label class="floating-label" for="reg-confirm">Confirm password</label>
                <div class="relative">
                  <InputText
                    id="reg-confirm"
                    v-model="confirm"
                    v-bind="confirmAttrs"
                    :type="showConfirm ? 'text' : 'password'"
                    placeholder="••••••••"
                    :invalid="!!errors.confirm"
                    autocomplete="new-password"
                    class="w-full stitch-input !pr-10"
                  />
                  <button
                    type="button"
                    class="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600 transition-colors"
                    @click="showConfirm = !showConfirm"
                  >
                    <AppIcon
                      :icon="showConfirm ? 'visibility_off' : 'visibility'"
                      class="text-[20px]"
                    />
                  </button>
                </div>
                <small
                  v-if="errors.confirm"
                  class="mt-1 text-red-500 text-xs flex items-center gap-1"
                >
                  <AppIcon icon="error" class="text-[13px]" />{{ errors.confirm }}
                </small>
              </div>

              <!-- Age (SD-12) -->
              <div class="form-field">
                <label
                  class="flex items-start gap-2 text-sm text-gray-700 cursor-pointer"
                  for="reg-age"
                >
                  <input
                    id="reg-age"
                    v-model="ageConfirmed"
                    v-bind="ageConfirmedAttrs"
                    type="checkbox"
                    class="mt-0.5 w-4 h-4 accent-blue-600 shrink-0"
                    :aria-invalid="errors.ageConfirmed ? 'true' : undefined"
                    aria-describedby="reg-age-help"
                  />
                  <span>I am 16 or older</span>
                </label>
                <small
                  id="reg-age-help"
                  class="mt-1 text-xs flex items-center gap-1"
                  :class="errors.ageConfirmed ? 'text-red-500' : 'text-gray-500'"
                >
                  <AppIcon v-if="errors.ageConfirmed" icon="error" class="text-[13px]" />{{
                    errors.ageConfirmed ??
                    'Younger learners join by invitation from their school or course.'
                  }}
                </small>
              </div>

              <!-- Submit; the terms open in a new tab, so what was typed stays -->
              <div class="form-field pt-1">
                <p class="mb-3 text-xs text-gray-500">
                  By creating an account you agree to the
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
                  :disabled="isSubmitting"
                  class="submit-btn w-full py-4 rounded-xl font-semibold text-white flex items-center justify-center gap-2 group transition-all disabled:opacity-60 disabled:cursor-not-allowed"
                  :class="submitState === 'error' ? 'submit-error' : ''"
                >
                  <AppIcon
                    icon="progress_activity"
                    class="text-[18px] animate-spin"
                    v-if="submitState === 'loading'"
                  />
                  <span>{{ submitState === 'loading' ? 'Sending code…' : 'Continue' }}</span>
                  <svg
                    v-if="submitState === 'idle'"
                    class="w-4 h-4 group-hover:translate-x-1 transition-transform"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      d="M14 5l7 7m0 0l-7 7m7-7H3"
                      stroke-linecap="round"
                      stroke-linejoin="round"
                      stroke-width="2"
                    />
                  </svg>
                </button>
              </div>
            </form>

            <p class="mt-5 text-center text-sm text-gray-500 form-field">
              Already have an account?
              <RouterLink to="/login" class="text-gray-900 font-semibold hover:underline"
                >Sign in</RouterLink
              >
            </p>
          </template>

          <!-- ══ STEP 2: OTP ══ -->
          <template v-else-if="step === 'otp'">
            <div class="text-center mb-6">
              <div
                class="w-14 h-14 bg-gray-900 rounded-2xl mx-auto mb-4 flex items-center justify-center shadow-lg"
              >
                <AppIcon icon="mark_email_read" class="text-white text-2xl" />
              </div>
              <h1 class="text-2xl font-bold text-gray-900 mb-1">Verify your email</h1>
              <p class="text-gray-500 text-sm">
                Enter the 8-digit code sent to<br />
                <span class="font-semibold text-gray-700">{{ pendingEmail }}</span>
              </p>
            </div>

            <!-- Countdown -->
            <div class="text-center mb-6">
              <span
                class="text-sm font-medium"
                :class="
                  countdown > 60
                    ? 'text-gray-500'
                    : countdown > 0
                      ? 'text-orange-500'
                      : 'text-red-500'
                "
              >
                {{ countdown > 0 ? `Code expires in ${countdownDisplay()}` : 'Code expired' }}
              </span>
            </div>

            <!-- OTP boxes -->
            <div class="flex gap-2 justify-center mb-6">
              <input
                v-for="(_, i) in otpDigits"
                :key="i"
                :ref="
                  el => {
                    if (el) otpInputs[i] = el as HTMLInputElement
                  }
                "
                v-model="otpDigits[i]"
                type="text"
                inputmode="numeric"
                maxlength="1"
                :disabled="otpLoading"
                class="otp-box"
                :class="otpLoading ? 'opacity-50' : ''"
                @input="onOtpInput(i, $event)"
                @keydown="onOtpKeydown(i, $event)"
                @paste="onOtpPaste"
              />
            </div>

            <!-- Loading indicator -->
            <div v-if="otpLoading" class="text-center mb-4">
              <AppIcon icon="progress_activity" class="text-[28px] animate-spin text-gray-400" />
            </div>

            <!-- Resend -->
            <div class="text-center">
              <button
                :disabled="resendCooldown > 0"
                class="text-sm font-medium transition-colors"
                :class="
                  resendCooldown > 0
                    ? 'text-gray-300 cursor-not-allowed'
                    : 'text-blue-500 hover:text-blue-700'
                "
                @click="resendOtp"
              >
                {{ resendCooldown > 0 ? `Resend in ${resendCooldown}s` : 'Resend code' }}
              </button>
            </div>

            <button
              class="mt-6 text-sm text-gray-400 hover:text-gray-600 transition-colors mx-auto block"
              @click="
                () => {
                  step = 'details'
                  otpDigits = Array(8).fill('')
                }
              "
            >
              ← Back to details
            </button>
          </template>

          <!-- ══ STEP 3: DONE ══ -->
          <template v-else-if="step === 'done'">
            <div class="text-center flex flex-col items-center gap-6">
              <div class="w-20 h-20 bg-green-50 rounded-full flex items-center justify-center">
                <AppIcon icon="check_circle" class="text-green-500 text-5xl" />
              </div>
              <div>
                <h1 class="text-2xl font-bold text-gray-900 mb-2">Account created!</h1>
                <p class="text-gray-500 text-sm max-w-xs mx-auto">
                  You're verified and logged in. Start exploring tutorials.
                </p>
              </div>
              <RouterLink
                to="/"
                class="submit-btn w-full py-4 rounded-xl font-semibold text-white flex items-center justify-center gap-2 group"
              >
                Go to dashboard
                <svg
                  class="w-4 h-4 group-hover:translate-x-1 transition-transform"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    d="M14 5l7 7m0 0l-7 7m7-7H3"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                  />
                </svg>
              </RouterLink>
            </div>
          </template>
        </div>
      </div>

      <!-- ── Right panel ─────────────────────────────────────────────── -->
      <div class="hidden lg:block w-1/2 h-full p-3 pl-0">
        <div class="w-full h-full rounded-[1.75rem] overflow-hidden relative">
          <img
            src="/register-hero.jpg"
            alt="Electronics and engineering"
            class="w-full h-full object-cover block"
          />

          <div
            class="absolute inset-0 bg-gradient-to-t from-gray-900/90 via-gray-900/40 to-transparent"
          />

          <div class="absolute top-6 right-6">
            <div
              class="bg-white/90 backdrop-blur-sm px-4 py-2 rounded-full shadow-lg flex items-center gap-2 border border-white/20"
            >
              <div class="w-2 h-2 rounded-full bg-green-500 animate-pulse-dot" />
              <span class="text-xs font-semibold text-gray-800">Open Enrollment</span>
            </div>
          </div>

          <div class="absolute bottom-10 left-10 right-10">
            <h2 ref="heroHeading" class="text-4xl font-bold text-white mb-4 leading-tight">
              <template v-if="step === 'details'">
                Start learning<br />
                <span class="text-blue-400 italic px-2 bg-white/10 rounded-lg inline-block mt-1"
                  >by building</span
                >
              </template>
              <template v-else-if="step === 'otp'">
                Check your<br />
                <span class="text-blue-400 italic px-2 bg-white/10 rounded-lg inline-block mt-1"
                  >inbox</span
                >
              </template>
              <template v-else>
                You're all<br />
                <span class="text-green-400 italic px-2 bg-white/10 rounded-lg inline-block mt-1"
                  >set!</span
                >
              </template>
            </h2>
            <p ref="heroBody" class="text-gray-300 mb-8 max-w-md text-sm leading-relaxed">
              <template v-if="step === 'details'"
                >Hands-on tutorials for engineers — from ESP32 firmware to Vue 3
                composables.</template
              >
              <template v-else-if="step === 'otp'"
                >We sent an 8-digit code to your email. It expires in 5 minutes.</template
              >
              <template v-else
                >Your account is active. Start exploring tutorials right away.</template
              >
            </p>
            <div ref="featureTags">
              <span
                class="text-xs text-gray-400 font-semibold uppercase tracking-wider flex items-center gap-1 mb-3"
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    d="M13 10V3L4 14h7v7l9-11h-7z"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                  />
                </svg>
                What's inside
              </span>
              <div class="flex flex-wrap gap-3">
                <span
                  v-for="(f, i) in [
                    { label: 'IoT & Embedded', color: 'bg-blue-400' },
                    { label: 'Vue 3 & Frontend', color: 'bg-green-400' },
                    { label: 'Security & Auth', color: 'bg-red-400' },
                  ]"
                  :key="i"
                  class="tag px-4 py-2 bg-gray-900/60 backdrop-blur-md border border-gray-700/50 rounded-full text-sm text-gray-200 flex items-center gap-2"
                >
                  <span :class="['w-1.5 h-1.5 rounded-full', f.color]" />
                  {{ f.label }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<style scoped>
.floating-label {
  position: absolute;
  top: -8px;
  left: 12px;
  background: white;
  padding: 0 4px;
  font-size: 11px;
  font-weight: 500;
  color: #4b5563;
  line-height: 1;
  z-index: 1;
}

:deep(.stitch-input.p-inputtext) {
  width: 100%;
  padding: 14px 16px;
  border-radius: var(--brand-radius);
  border: 1.5px solid #d1d5db;
  background: transparent;
  font-size: 14px;
  color: #111827;
  transition:
    border-color 0.15s,
    box-shadow 0.15s;
  outline: none;
}

:deep(.stitch-input.p-inputtext::placeholder) {
  color: #9ca3af;
}
:deep(.stitch-input.p-inputtext:focus) {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.15);
}
:deep(.stitch-input.p-inputtext.p-invalid) {
  border-color: #ef4444;
}
:deep(.stitch-input.p-inputtext.p-invalid:focus) {
  box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.12);
}

/* ── OTP boxes ─────────────────────────────────────────────────────── */
.otp-box {
  width: 36px;
  height: 44px;
  text-align: center;
  font-size: 1.1rem;
  font-weight: 700;
  border: 1.5px solid #d1d5db;
  border-radius: var(--brand-radius);
  outline: none;
  transition:
    border-color 0.15s,
    box-shadow 0.15s;
  color: #111827;
  background: transparent;
}
.otp-box:focus {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.15);
}

/* ── Submit button ─────────────────────────────────────────────────── */
.submit-btn {
  background: #111827;
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.2);
}
.submit-btn:not(:disabled):hover {
  background: #1f2937;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.28);
  transform: translateY(-1px);
}
.submit-btn:not(:disabled):active {
  transform: translateY(0);
}
.submit-error {
  background: #dc2626 !important;
}

@keyframes pulseDot {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.4;
  }
}
.animate-pulse-dot {
  animation: pulseDot 2s ease-in-out infinite;
}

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
</style>
