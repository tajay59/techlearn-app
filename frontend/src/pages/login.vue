<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useToast } from 'primevue/usetoast'
import { useForm } from 'vee-validate'
import { toTypedSchema } from '@vee-validate/zod'
import { z } from 'zod'
import { useAuthStore } from '@/stores/auth'
import { apiErrorMessage, isRateLimit } from '@/utils/apiError'
import { gsap } from 'gsap'
import InputText from 'primevue/inputtext'
import SecondStepForm from '@/components/account/SecondStepForm.vue'
import type { SecondStep } from '@/types/secondFactor'

const router = useRouter()
const route = useRoute()
const toast = useToast()
const auth = useAuthStore()

const showPassword = ref(false)
const submitState = ref<'idle' | 'loading' | 'success' | 'error'>('idle')
const secondStep = ref<SecondStep | null>(null) // the password was right, more is needed
const notice = ref('')

const card = ref<HTMLElement | null>(null)
const formEl = ref<HTMLElement | null>(null)
const heroHeading = ref<HTMLElement | null>(null)
const heroBody = ref<HTMLElement | null>(null)
const featureTags = ref<HTMLElement | null>(null)

const schema = toTypedSchema(
  z.object({
    email: z.string().email('Enter a valid email address'),
    password: z.string().min(1, 'Password is required'),
  }),
)

const { handleSubmit, defineField, errors, isSubmitting, setFieldValue } = useForm({
  validationSchema: schema,
})

const [email, emailAttrs] = defineField('email')
const [password, passwordAttrs] = defineField('password')

const onSubmit = handleSubmit(async values => {
  submitState.value = 'loading'
  notice.value = ''
  try {
    secondStep.value = await auth.login(values.email, values.password)
    if (secondStep.value) {
      submitState.value = 'idle'
      return
    }
    submitState.value = 'success'
    await nextTick()
    gsap.to(card.value, {
      scale: 1.01,
      duration: 0.12,
      yoyo: true,
      repeat: 1,
      ease: 'power2.out',
      onComplete: enter,
    })
  } catch (err: any) {
    submitState.value = 'error'
    const detail = (isRateLimit(err) && apiErrorMessage(err)) || 'Invalid email or password'
    toast.add({ severity: 'error', summary: 'Login failed', detail, life: 4000 })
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

function enter() {
  router.push((route.query.redirect as string) ?? '/')
}

/** Back to the password: the person asked for it, or the sign-in has ended. */
async function restart(message: string) {
  secondStep.value = null
  notice.value = message
  setFieldValue('password', '', false)
  await nextTick()
  document.getElementById('password')?.focus()
}

onMounted(async () => {
  await nextTick()

  // Card entrance
  gsap.from(card.value, { scale: 0.97, opacity: 0, duration: 0.6, ease: 'expo.out' })

  // Form fields cascade
  const fields = formEl.value?.querySelectorAll('.form-field') ?? []
  gsap.from(fields, {
    y: 16,
    opacity: 0,
    duration: 0.4,
    stagger: 0.08,
    ease: 'power2.out',
    delay: 0.25,
  })

  // Right panel content stagger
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
  <!-- Page background -->
  <div class="fixed inset-0 bg-gray-100 flex items-center justify-center p-4 lg:p-8 font-sans">
    <!-- Card -->
    <main
      ref="card"
      class="w-full max-w-6xl h-[90vh] min-h-[640px] bg-white rounded-[2rem] shadow-2xl overflow-hidden flex flex-col lg:flex-row border border-gray-100"
    >
      <!-- ── Left panel: form ────────────────────────────────────────── -->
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
          class="max-w-sm w-full mx-auto flex flex-col justify-center flex-grow py-8"
        >
          <SecondStepForm v-if="secondStep" :step="secondStep" @done="enter" @restart="restart" />

          <template v-else>
            <!-- Logo + heading -->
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
                    d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                  />
                </svg>
              </div>
              <h1 class="text-2xl font-bold text-gray-900 mb-1">Welcome back</h1>
              <p class="text-gray-500 text-sm">Sign in to continue your journey.</p>
            </div>

            <!-- Register / Login toggle -->
            <div class="bg-gray-100 p-1 rounded-full flex max-w-[240px] mx-auto mb-8 form-field">
              <RouterLink
                to="/register"
                class="flex-1 py-2 px-4 text-sm font-medium text-gray-500 hover:text-gray-900 rounded-full text-center transition-all"
                >Register</RouterLink
              >
              <span
                class="flex-1 py-2 px-4 text-sm font-semibold bg-gray-900 text-white rounded-full text-center shadow-sm select-none"
              >
                Login
              </span>
            </div>

            <p class="text-sm text-red-700" :class="notice ? 'mb-4' : ''" role="alert">
              {{ notice }}
            </p>

            <!-- Form -->
            <form class="space-y-4" novalidate @submit.prevent="onSubmit">
              <!-- Email -->
              <div class="form-field">
                <div class="relative">
                  <label class="floating-label" for="email">Email</label>
                  <InputText
                    id="email"
                    v-model="email"
                    v-bind="emailAttrs"
                    type="email"
                    placeholder="name@example.com"
                    :invalid="!!errors.email"
                    autocomplete="email"
                    class="w-full stitch-input"
                  />
                </div>
                <small
                  v-if="errors.email"
                  class="mt-1 text-red-500 text-xs flex items-center gap-1"
                >
                  <AppIcon icon="error" class="text-[13px]" />{{ errors.email }}
                </small>
              </div>

              <!-- Password -->
              <div class="form-field">
                <div class="flex justify-between items-center mb-1">
                  <label class="text-xs font-medium text-gray-600" for="password">Password</label>
                  <RouterLink
                    to="/forgot-password"
                    class="text-xs text-blue-500 hover:text-blue-700 transition-colors"
                  >
                    Forgot password?
                  </RouterLink>
                </div>
                <div class="relative">
                  <InputText
                    id="password"
                    v-model="password"
                    v-bind="passwordAttrs"
                    :type="showPassword ? 'text' : 'password'"
                    placeholder="••••••••"
                    :invalid="!!errors.password"
                    autocomplete="current-password"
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

              <!-- Submit -->
              <div class="form-field pt-2">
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
                  <AppIcon
                    icon="check_circle"
                    class="text-[18px]"
                    v-else-if="submitState === 'success'"
                  />
                  <span>{{
                    submitState === 'loading'
                      ? 'Signing in…'
                      : submitState === 'success'
                        ? 'Welcome back!'
                        : 'Sign In'
                  }}</span>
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
              Don't have an account?
              <RouterLink to="/register" class="text-gray-900 font-semibold hover:underline"
                >Sign up</RouterLink
              >
            </p>
          </template>
        </div>
      </div>

      <!-- ── Right panel: image + overlay ───────────────────────────── -->
      <div class="hidden lg:block w-1/2 h-full p-3 pl-0">
        <div class="w-full h-full rounded-[1.75rem] overflow-hidden relative">
          <!-- Background image -->
          <img
            src="/login-hero.jpg"
            alt="Engineering visualization"
            class="w-full h-full object-cover"
          />

          <!-- Gradient overlay -->
          <div
            class="absolute inset-0 bg-gradient-to-t from-gray-900/90 via-gray-900/40 to-transparent"
          />

          <!-- Top-right badge -->
          <div class="absolute top-6 right-6">
            <div
              class="bg-white/90 backdrop-blur-sm px-4 py-2 rounded-full shadow-lg flex items-center gap-2 border border-white/20"
            >
              <div class="w-2 h-2 rounded-full bg-green-500 animate-pulse-dot" />
              <span class="text-xs font-semibold text-gray-800">System Online</span>
            </div>
          </div>

          <!-- Bottom content -->
          <div class="absolute bottom-10 left-10 right-10">
            <h2 ref="heroHeading" class="text-4xl font-bold text-white mb-4 leading-tight">
              Build the Future of<br />
              <span class="text-blue-400 italic px-2 bg-white/10 rounded-lg inline-block mt-1"
                >Engineering</span
              >
            </h2>
            <p ref="heroBody" class="text-gray-300 mb-8 max-w-md text-sm leading-relaxed">
              Join a community of experts and master complex systems through interactive tutorials.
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
                Features
              </span>
              <div class="flex flex-wrap gap-3">
                <span
                  v-for="(f, i) in [
                    { label: 'Interactive', color: 'bg-blue-400' },
                    { label: 'Self-hosted', color: 'bg-yellow-400' },
                    { label: 'Engineer-first', color: 'bg-green-400' },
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
/* ── Floating label inputs ──────────────────────────────────────────── */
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

/* ── PrimeVue input overrides ───────────────────────────────────────── */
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

/* ── Submit button ──────────────────────────────────────────────────── */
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

/* ── Green pulse dot ────────────────────────────────────────────────── */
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

/* ── Spin ───────────────────────────────────────────────────────────── */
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
