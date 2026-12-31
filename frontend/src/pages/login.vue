<script setup lang="ts">
import { ref, nextTick } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useToast } from '@/composables/useToast'
import { useForm } from 'vee-validate'
import { toTypedSchema } from '@vee-validate/zod'
import { z } from 'zod'
import { useAuthStore } from '@/stores/auth'
import { apiErrorMessage, isRateLimit } from '@/utils/apiError'
import AccountField from '@/components/account/AccountField.vue'
import AccountPage from '@/components/account/AccountPage.vue'
import SecondStepForm from '@/components/account/SecondStepForm.vue'
import type { SecondStep } from '@/types/secondFactor'

const router = useRouter()
const route = useRoute()
const toast = useToast()
const auth = useAuthStore()

const submitState = ref<'idle' | 'loading' | 'success'>('idle')
const secondStep = ref<SecondStep | null>(null) // the password was right, more is needed
const notice = ref('')

const schema = toTypedSchema(
  z.object({
    email: z.string().email('Enter a valid email address'),
    password: z.string().min(1, 'Password is required'),
  }),
)

const { handleSubmit, defineField, errors, isSubmitting, setFieldValue } = useForm({
  validationSchema: schema,
  // Empty, not undefined: an untouched field then gets its own message.
  initialValues: { email: '', password: '' },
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
    enter()
  } catch (err: any) {
    submitState.value = 'idle'
    const detail = (isRateLimit(err) && apiErrorMessage(err)) || 'Invalid email or password'
    toast.add({ severity: 'error', summary: 'Login failed', detail, life: 4000 })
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
</script>

<template>
  <AccountPage
    :title="secondStep ? undefined : 'Welcome back'"
    lead="Sign in to continue your journey."
  >
    <SecondStepForm v-if="secondStep" :step="secondStep" @done="enter" @restart="restart" />

    <form v-else class="flex flex-col gap-5" novalidate @submit.prevent="onSubmit">
      <p
        class="rounded-brand text-[14px] text-st-danger"
        :class="notice ? 'bg-st-danger-tint px-3.5 py-2.5' : '-mb-5'"
        role="alert"
      >
        {{ notice }}
      </p>
      <AccountField
        id="email"
        v-model="email"
        v-bind="emailAttrs"
        label="Email"
        type="email"
        placeholder="name@example.com"
        autocomplete="email"
        :error="errors.email"
      />
      <AccountField
        id="password"
        v-model="password"
        v-bind="passwordAttrs"
        label="Password"
        type="password"
        autocomplete="current-password"
        :error="errors.password"
      >
        <template #aside>
          <RouterLink to="/forgot-password" class="link text-[13px]">Forgot password?</RouterLink>
        </template>
      </AccountField>
      <VBtn type="submit" color="primary" size="large" block class="mt-1" :disabled="isSubmitting">
        <AppIcon
          v-if="submitState === 'loading'"
          icon="progress_activity"
          size="18"
          class="mr-2 animate-spin"
        />
        {{
          submitState === 'loading'
            ? 'Signing in…'
            : submitState === 'success'
              ? 'Welcome back!'
              : 'Sign In'
        }}
      </VBtn>
    </form>

    <template v-if="!secondStep" #footer>
      Don't have an account?
      <RouterLink to="/register" class="link">Sign up</RouterLink>
    </template>
  </AccountPage>
</template>
