<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useForm } from 'vee-validate'
import { toTypedSchema } from '@vee-validate/zod'
import { z } from 'zod'
import api from '@/composables/useApi'
import { apiErrorMessage, isRateLimit } from '@/utils/apiError'
import AccountField from '@/components/account/AccountField.vue'
import AccountPage from '@/components/account/AccountPage.vue'

const router = useRouter()

const submitState = ref<'idle' | 'loading' | 'sent'>('idle')
const limitError = ref('')

const schema = toTypedSchema(
  z.object({
    email: z.string().email('Enter a valid email address'),
  }),
)

const { handleSubmit, defineField, errors, isSubmitting } = useForm({
  validationSchema: schema,
  initialValues: { email: '' },
})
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
</script>

<template>
  <AccountPage title="Forgot password?" lead="Enter your email and we'll send a reset code.">
    <div
      v-if="submitState === 'sent'"
      role="status"
      class="flex gap-3 rounded-brand bg-st-success-tint p-4 text-[14px] leading-[1.55]"
    >
      <AppIcon icon="check_circle" size="20" class="mt-px text-st-success" />
      <div>
        <p class="font-semibold text-b-ink">Check your email</p>
        <p class="mt-0.5 text-b-ink2">
          If that address is registered, an 8-digit code is on its way. Redirecting to the next
          step…
        </p>
      </div>
    </div>

    <form v-else class="flex flex-col gap-5" novalidate @submit.prevent="onSubmit">
      <AccountField
        id="fp-email"
        v-model="email"
        v-bind="emailAttrs"
        label="Email"
        type="email"
        placeholder="name@example.com"
        autocomplete="email"
        :error="errors.email"
      />
      <p
        v-if="limitError"
        role="alert"
        class="flex items-start gap-1.5 text-[13px] leading-[1.45] text-st-danger"
      >
        <AppIcon icon="error" size="16" class="mt-px" />{{ limitError }}
      </p>
      <VBtn type="submit" color="primary" size="large" block class="mt-1" :disabled="isSubmitting">
        <AppIcon
          v-if="submitState === 'loading'"
          icon="progress_activity"
          size="18"
          class="mr-2 animate-spin"
        />
        {{ submitState === 'loading' ? 'Sending…' : 'Send reset code' }}
      </VBtn>
    </form>

    <template #footer>
      Remembered it?
      <RouterLink to="/login" class="link">Back to sign in</RouterLink>
    </template>
  </AccountPage>
</template>
