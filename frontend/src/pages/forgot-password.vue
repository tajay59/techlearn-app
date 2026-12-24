<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { useForm } from 'vee-validate'
import { toTypedSchema } from '@vee-validate/zod'
import { z } from 'zod'
import { gsap } from 'gsap'
import api from '@/composables/useApi'
import { apiErrorMessage, isRateLimit } from '@/utils/apiError'
import InputText from 'primevue/inputtext'

const router = useRouter()

const submitState = ref<'idle' | 'loading' | 'sent'>('idle')
const limitError = ref('')
const card = ref<HTMLElement | null>(null)
const formEl = ref<HTMLElement | null>(null)
const heroHeading = ref<HTMLElement | null>(null)
const heroBody = ref<HTMLElement | null>(null)

const schema = toTypedSchema(
  z.object({
    email: z.string().email('Enter a valid email address'),
  }),
)

const { handleSubmit, defineField, errors, isSubmitting } = useForm({ validationSchema: schema })
const [email, emailAttrs] = defineField('email')

const onSubmit = handleSubmit(async values => {
  submitState.value = 'loading'
  limitError.value = ''
  try {
    await api.post('/auth/forgot-password', { email: values.email })
  } catch (err: any) {
    // Otherwise always show success — backend never leaks registration status.
    // A rate limit sent no code for any address, so it says so.
    if (isRateLimit(err)) {
      limitError.value = apiErrorMessage(err) ?? ''
      submitState.value = 'idle'
      return
    }
  }
  submitState.value = 'sent'
  setTimeout(() => router.push(`/reset-password?email=${encodeURIComponent(values.email)}`), 2200)
})

onMounted(async () => {
  await nextTick()
  gsap.from(card.value, { scale: 0.97, opacity: 0, duration: 0.6, ease: 'expo.out' })
  const fields = formEl.value?.querySelectorAll('.form-field') ?? []
  gsap.from(fields, {
    y: 16,
    opacity: 0,
    duration: 0.4,
    stagger: 0.08,
    ease: 'power2.out',
    delay: 0.25,
  })
  gsap.from(heroHeading.value, { y: 30, opacity: 0, duration: 0.7, ease: 'power3.out', delay: 0.3 })
  gsap.from(heroBody.value, { y: 20, opacity: 0, duration: 0.6, ease: 'power3.out', delay: 0.5 })
})
</script>

<template>
  <div class="fixed inset-0 bg-gray-100 flex items-center justify-center p-4 lg:p-8 font-sans">
    <main
      ref="card"
      class="w-full max-w-6xl h-[90vh] min-h-[580px] bg-white rounded-[2rem] shadow-2xl overflow-hidden flex flex-col lg:flex-row border border-gray-100"
    >
      <!-- ── Left panel: form ────────────────────────────────────────── -->
      <div class="w-full lg:w-1/2 h-full flex flex-col p-6 lg:p-10 overflow-y-auto">
        <div class="flex justify-between items-center mb-auto">
          <RouterLink
            to="/login"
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
          <!-- Icon + heading -->
          <div class="text-center mb-8 form-field">
            <div
              class="w-14 h-14 bg-gray-900 rounded-2xl mx-auto mb-5 flex items-center justify-center shadow-lg"
            >
              <svg class="w-7 h-7 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                />
              </svg>
            </div>
            <h1 class="text-2xl font-bold text-gray-900 mb-1">Forgot password?</h1>
            <p class="text-gray-500 text-sm">Enter your email and we'll send a reset code.</p>
          </div>

          <!-- Sent confirmation -->
          <Transition name="fade">
            <div v-if="submitState === 'sent'" class="text-center py-4 form-field">
              <div
                class="w-14 h-14 rounded-full bg-green-100 flex items-center justify-center mx-auto mb-4"
              >
                <svg
                  class="w-7 h-7 text-green-600"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    d="M5 13l4 4L19 7"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                  />
                </svg>
              </div>
              <p class="text-sm font-semibold text-gray-800 mb-1">Check your email</p>
              <p class="text-xs text-gray-500">
                If that address is registered, an 8-digit code is on its way.<br />Redirecting to
                the next step…
              </p>
            </div>
          </Transition>

          <!-- Form -->
          <form
            v-if="submitState !== 'sent'"
            class="space-y-4"
            novalidate
            @submit.prevent="onSubmit"
          >
            <div class="form-field">
              <div class="relative">
                <label class="floating-label" for="fp-email">Email</label>
                <InputText
                  id="fp-email"
                  v-model="email"
                  v-bind="emailAttrs"
                  type="email"
                  placeholder="name@example.com"
                  :invalid="!!errors.email"
                  autocomplete="email"
                  class="w-full stitch-input"
                />
              </div>
              <small v-if="errors.email" class="mt-1 text-red-500 text-xs flex items-center gap-1">
                <AppIcon icon="error" class="text-[13px]" />{{ errors.email }}
              </small>
            </div>

            <p v-if="limitError" role="alert" class="text-red-500 text-xs flex items-center gap-1">
              <AppIcon icon="error" class="text-[13px]" />{{ limitError }}
            </p>

            <div class="form-field pt-2">
              <button
                type="submit"
                :disabled="isSubmitting"
                class="submit-btn w-full py-4 rounded-xl font-semibold text-white flex items-center justify-center gap-2 group transition-all disabled:opacity-60 disabled:cursor-not-allowed"
              >
                <AppIcon
                  icon="progress_activity"
                  class="text-[18px] animate-spin"
                  v-if="submitState === 'loading'"
                />
                <span>{{ submitState === 'loading' ? 'Sending…' : 'Send reset code' }}</span>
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

          <p class="mt-6 text-center text-sm text-gray-500 form-field">
            Remembered it?
            <RouterLink to="/login" class="text-gray-900 font-semibold hover:underline"
              >Back to sign in</RouterLink
            >
          </p>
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
              Account recovery<br />
              <span class="text-blue-400 italic px-2 bg-white/10 rounded-lg inline-block mt-1"
                >made simple</span
              >
            </h2>
            <p ref="heroBody" class="text-gray-300 max-w-md text-sm leading-relaxed">
              We'll email you a one-time 8-digit code. Enter it on the next page to set a new
              password.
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

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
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
