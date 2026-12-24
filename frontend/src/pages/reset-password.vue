<script setup lang="ts">
import { ref, onMounted, nextTick, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useToast } from 'primevue/usetoast'
import { gsap } from 'gsap'
import { z } from 'zod'
import api from '@/composables/useApi'
import InputText from 'primevue/inputtext'
import { apiErrorMessage } from '@/utils/apiError'

const router = useRouter()
const route = useRoute()
const toast = useToast()

// ── State ──────────────────────────────────────────────────────────────────
type Step = 'otp' | 'password' | 'done'
const step = ref<Step>('otp')

const email = ref((route.query.email as string) ?? '')
const otpError = ref('')
const otpLoading = ref(false)

const resetToken = ref('')
const newPassword = ref('')
const confirmPw = ref('')
const showPassword = ref(false)
const showConfirm = ref(false)
const pwError = ref('')
const pwLoading = ref(false)

// ── Refs ───────────────────────────────────────────────────────────────────
const card = ref<HTMLElement | null>(null)
const formEl = ref<HTMLElement | null>(null)
const heroHeading = ref<HTMLElement | null>(null)
const heroBody = ref<HTMLElement | null>(null)

// ── OTP input handling ─────────────────────────────────────────────────────
const otpDigits = ref<string[]>(Array(8).fill(''))
const otpRefs = ref<(HTMLInputElement | null)[]>(Array(8).fill(null))

const otpValue = computed(() => otpDigits.value.join(''))

function onOtpInput(i: number, e: Event) {
  const val = (e.target as HTMLInputElement).value.replace(/\D/g, '')
  otpDigits.value[i] = val.slice(-1)
  if (val && i < 7) otpRefs.value[i + 1]?.focus()
}

function onOtpKeydown(i: number, e: KeyboardEvent) {
  if (e.key === 'Backspace' && !otpDigits.value[i] && i > 0) {
    otpRefs.value[i - 1]?.focus()
  }
}

function onOtpPaste(e: ClipboardEvent) {
  e.preventDefault()
  const digits = (e.clipboardData?.getData('text') ?? '').replace(/\D/g, '').slice(0, 8)
  digits.split('').forEach((d, i) => {
    otpDigits.value[i] = d
  })
  const next = Math.min(digits.length, 7)
  nextTick(() => otpRefs.value[next]?.focus())
}

// ── Step 1: verify OTP ─────────────────────────────────────────────────────
async function verifyOtp() {
  if (otpValue.value.length < 8) {
    otpError.value = 'Enter the full 8-digit code'
    return
  }
  otpError.value = ''
  otpLoading.value = true
  try {
    const res = await api.post('/auth/verify-otp', { email: email.value, otp: otpValue.value })
    resetToken.value = res.data.reset_token
    step.value = 'password'
    await nextTick()
    animateFields()
  } catch (err: any) {
    otpError.value = apiErrorMessage(err) ?? 'Invalid or expired code'
    otpDigits.value = Array(8).fill('')
    otpRefs.value[0]?.focus()
  } finally {
    otpLoading.value = false
  }
}

const passwordSchema = z
  .string()
  .min(8, 'At least 8 characters')
  .max(72, 'Password too long')
  .regex(/[A-Z]/, 'At least one uppercase letter')
  .regex(/[~`!@#$%^&*()\-_+=[\]{};':"\\|,.<>/?]/, 'At least one special character')

// ── Step 2: set new password ───────────────────────────────────────────────
async function submitPassword() {
  const parsed = passwordSchema.safeParse(newPassword.value)
  if (!parsed.success) {
    pwError.value = parsed.error.issues[0].message
    return
  }
  if (newPassword.value !== confirmPw.value) {
    pwError.value = 'Passwords do not match'
    return
  }
  pwError.value = ''
  pwLoading.value = true
  try {
    await api.post('/auth/reset-password', {
      reset_token: resetToken.value,
      new_password: newPassword.value,
    })
    step.value = 'done'
  } catch (err: any) {
    const detail = apiErrorMessage(err) ?? 'Reset failed. Please request a new code.'
    toast.add({ severity: 'error', summary: 'Error', detail, life: 6000 })
  } finally {
    pwLoading.value = false
  }
}

// ── Resend OTP ─────────────────────────────────────────────────────────────
const resendCooldown = ref(0)
let cooldownTimer: ReturnType<typeof setInterval> | null = null

async function resendCode() {
  if (resendCooldown.value > 0 || !email.value) return
  try {
    await api.post('/auth/forgot-password', { email: email.value })
    toast.add({
      severity: 'success',
      summary: 'Code sent',
      detail: 'A new code has been emailed',
      life: 3000,
    })
    otpDigits.value = Array(8).fill('')
    otpRefs.value[0]?.focus()
    resendCooldown.value = 60
    cooldownTimer = setInterval(() => {
      resendCooldown.value--
      if (resendCooldown.value <= 0 && cooldownTimer) clearInterval(cooldownTimer)
    }, 1000)
  } catch {
    toast.add({ severity: 'error', summary: 'Error', detail: 'Could not resend code', life: 3000 })
  }
}

function animateFields() {
  const fields = formEl.value?.querySelectorAll('.form-field') ?? []
  gsap.from(fields, { y: 16, opacity: 0, duration: 0.4, stagger: 0.07, ease: 'power2.out' })
}

onMounted(async () => {
  await nextTick()
  gsap.from(card.value, { scale: 0.97, opacity: 0, duration: 0.6, ease: 'expo.out' })
  animateFields()
  gsap.from(heroHeading.value, { y: 30, opacity: 0, duration: 0.7, ease: 'power3.out', delay: 0.3 })
  gsap.from(heroBody.value, { y: 20, opacity: 0, duration: 0.6, ease: 'power3.out', delay: 0.5 })
  // If arrived without an email (navigated directly), go back to forgot-password
  if (!email.value) router.replace('/forgot-password')
})
</script>

<template>
  <div class="fixed inset-0 bg-gray-100 flex items-center justify-center p-4 lg:p-8 font-sans">
    <main
      ref="card"
      class="w-full max-w-6xl h-[90vh] min-h-[600px] bg-white rounded-[2rem] shadow-2xl overflow-hidden flex flex-col lg:flex-row border border-gray-100"
    >
      <!-- ── Left panel: form ────────────────────────────────────────── -->
      <div class="w-full lg:w-1/2 h-full flex flex-col p-6 lg:p-10 overflow-y-auto">
        <div class="flex justify-between items-center mb-auto">
          <RouterLink
            to="/forgot-password"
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

        <div
          ref="formEl"
          class="max-w-sm w-full mx-auto flex flex-col justify-center flex-grow py-8"
        >
          <!-- ── Step: done ──────────────────────────────────────────── -->
          <template v-if="step === 'done'">
            <div class="text-center form-field">
              <div
                class="w-16 h-16 rounded-full bg-green-100 flex items-center justify-center mx-auto mb-5"
              >
                <svg
                  class="w-8 h-8 text-green-600"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    d="M5 13l4 4L19 7"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2.5"
                  />
                </svg>
              </div>
              <h1 class="text-2xl font-bold text-gray-900 mb-2">Password updated!</h1>
              <p class="text-gray-500 text-sm mb-8">
                Your new password has been saved. You can now sign in.
              </p>
              <RouterLink
                to="/login"
                class="submit-btn w-full py-4 rounded-xl font-semibold text-white flex items-center justify-center gap-2 no-underline transition-all"
              >
                Go to sign in
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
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

          <!-- ── Step: OTP ───────────────────────────────────────────── -->
          <template v-else-if="step === 'otp'">
            <div class="text-center mb-8 form-field">
              <div
                class="w-14 h-14 bg-gray-900 rounded-2xl mx-auto mb-5 flex items-center justify-center shadow-lg"
              >
                <svg
                  class="w-7 h-7 text-white"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                  />
                </svg>
              </div>
              <h1 class="text-2xl font-bold text-gray-900 mb-1">Enter reset code</h1>
              <p class="text-gray-500 text-sm">
                We sent an 8-digit code to<br />
                <span class="font-medium text-gray-800">{{ email }}</span>
              </p>
            </div>

            <!-- OTP digit boxes -->
            <div class="form-field">
              <div class="flex gap-2 justify-center mb-2" @paste="onOtpPaste">
                <input
                  v-for="(_, i) in otpDigits"
                  :key="i"
                  :ref="
                    el => {
                      otpRefs[i] = el as HTMLInputElement
                    }
                  "
                  v-model="otpDigits[i]"
                  type="text"
                  inputmode="numeric"
                  maxlength="1"
                  class="otp-box"
                  :class="otpError ? 'border-red-400' : 'border-gray-300 focus:border-blue-500'"
                  @input="onOtpInput(i, $event)"
                  @keydown="onOtpKeydown(i, $event)"
                />
              </div>
              <p
                v-if="otpError"
                class="text-center text-red-500 text-xs mt-1 flex items-center justify-center gap-1"
              >
                <AppIcon icon="error" class="text-[13px]" />{{ otpError }}
              </p>
            </div>

            <div class="form-field pt-3">
              <button
                :disabled="otpLoading || otpValue.length < 8"
                class="submit-btn w-full py-4 rounded-xl font-semibold text-white flex items-center justify-center gap-2 transition-all disabled:opacity-60 disabled:cursor-not-allowed"
                @click="verifyOtp"
              >
                <AppIcon
                  icon="progress_activity"
                  class="text-[18px] animate-spin"
                  v-if="otpLoading"
                />
                <span>{{ otpLoading ? 'Verifying…' : 'Verify code' }}</span>
              </button>
            </div>

            <p class="mt-5 text-center text-sm text-gray-500 form-field">
              Didn't receive it?
              <button
                class="font-semibold transition-colors"
                :class="
                  resendCooldown > 0
                    ? 'text-gray-400 cursor-default'
                    : 'text-gray-900 hover:underline'
                "
                :disabled="resendCooldown > 0"
                @click="resendCode"
              >
                {{ resendCooldown > 0 ? `Resend in ${resendCooldown}s` : 'Resend code' }}
              </button>
            </p>
          </template>

          <!-- ── Step: new password ──────────────────────────────────── -->
          <template v-else-if="step === 'password'">
            <div class="text-center mb-8 form-field">
              <div
                class="w-14 h-14 bg-gray-900 rounded-2xl mx-auto mb-5 flex items-center justify-center shadow-lg"
              >
                <svg
                  class="w-7 h-7 text-white"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                  />
                </svg>
              </div>
              <h1 class="text-2xl font-bold text-gray-900 mb-1">Set new password</h1>
              <p class="text-gray-500 text-sm">Choose a strong password for your account.</p>
            </div>

            <div class="space-y-4">
              <!-- New password -->
              <div class="form-field">
                <label class="floating-label" for="new-password">New password</label>
                <div class="relative">
                  <InputText
                    id="new-password"
                    v-model="newPassword"
                    :type="showPassword ? 'text' : 'password'"
                    placeholder="At least 8 characters"
                    :invalid="!!pwError && pwError.includes('8')"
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
              </div>

              <!-- Confirm password -->
              <div class="form-field">
                <label class="floating-label" for="confirm-password">Confirm password</label>
                <div class="relative">
                  <InputText
                    id="confirm-password"
                    v-model="confirmPw"
                    :type="showConfirm ? 'text' : 'password'"
                    placeholder="••••••••"
                    :invalid="!!pwError && pwError.includes('match')"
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
                <small v-if="pwError" class="mt-1 text-red-500 text-xs flex items-center gap-1">
                  <AppIcon icon="error" class="text-[13px]" />{{ pwError }}
                </small>
              </div>

              <div class="form-field pt-1">
                <button
                  :disabled="pwLoading"
                  class="submit-btn w-full py-4 rounded-xl font-semibold text-white flex items-center justify-center gap-2 group transition-all disabled:opacity-60 disabled:cursor-not-allowed"
                  @click="submitPassword"
                >
                  <AppIcon
                    icon="progress_activity"
                    class="text-[18px] animate-spin"
                    v-if="pwLoading"
                  />
                  <span>{{ pwLoading ? 'Saving…' : 'Update password' }}</span>
                  <svg
                    v-if="!pwLoading"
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
            </div>
          </template>
        </div>
      </div>

      <!-- ── Right panel ─────────────────────────────────────────────── -->
      <div class="hidden lg:block w-1/2 h-full p-3 pl-0">
        <div class="w-full h-full rounded-[1.75rem] overflow-hidden relative">
          <img
            src="/password-hero.jpg"
            alt="Engineering visualization"
            class="w-full h-full object-cover"
          />
          <div
            class="absolute inset-0 bg-gradient-to-t from-gray-900/90 via-gray-900/40 to-transparent"
          />
          <div class="absolute bottom-10 left-10 right-10">
            <h2 ref="heroHeading" class="text-4xl font-bold text-white mb-4 leading-tight">
              <template v-if="step === 'otp'"
                >Verify your<br /><span
                  class="text-blue-400 italic px-2 bg-white/10 rounded-lg inline-block mt-1"
                  >identity</span
                ></template
              >
              <template v-else-if="step === 'password'"
                >Create a new<br /><span
                  class="text-blue-400 italic px-2 bg-white/10 rounded-lg inline-block mt-1"
                  >password</span
                ></template
              >
              <template v-else
                >You're all<br /><span
                  class="text-green-400 italic px-2 bg-white/10 rounded-lg inline-block mt-1"
                  >set!</span
                ></template
              >
            </h2>
            <p ref="heroBody" class="text-gray-300 max-w-md text-sm leading-relaxed">
              <template v-if="step === 'otp'"
                >Enter the 8-digit code we sent to your email to confirm it's you.</template
              >
              <template v-else-if="step === 'password'"
                >Almost done — choose a strong new password to secure your account.</template
              >
              <template v-else
                >Your password has been updated. Sign in to continue your engineering
                journey.</template
              >
            </p>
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

/* OTP digit boxes */
.otp-box {
  width: 44px;
  height: 52px;
  text-align: center;
  font-size: 1.25rem;
  font-weight: 700;
  border: 1.5px solid;
  border-radius: var(--brand-radius);
  outline: none;
  transition:
    border-color 0.15s,
    box-shadow 0.15s;
  color: #111827;
  caret-color: #3b82f6;
}

.otp-box:focus {
  border-color: #3b82f6 !important;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.15);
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
