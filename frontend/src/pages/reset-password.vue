<script setup lang="ts">
import { ref, onMounted, computed, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useToast } from '@/composables/useToast'
import { z } from 'zod'
import api from '@/composables/useApi'
import { apiErrorMessage } from '@/utils/apiError'
import AccountField from '@/components/account/AccountField.vue'
import AccountPage from '@/components/account/AccountPage.vue'
import CodeBoxes from '@/components/account/CodeBoxes.vue'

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
const pwError = ref('')
const pwLoading = ref(false)
const mismatch = computed(() => pwError.value === 'Passwords do not match')

// ── The code ───────────────────────────────────────────────────────────────
const otpDigits = ref<string[]>(Array(8).fill(''))
const codeBoxes = ref<InstanceType<typeof CodeBoxes> | null>(null)
const otpValue = computed(() => otpDigits.value.join(''))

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
  } catch (err: any) {
    otpError.value = apiErrorMessage(err) ?? 'Invalid or expired code'
    otpDigits.value = Array(8).fill('')
    codeBoxes.value?.focus()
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
    codeBoxes.value?.focus()
    resendCooldown.value = 60
    cooldownTimer = setInterval(() => {
      resendCooldown.value--
      if (resendCooldown.value <= 0 && cooldownTimer) clearInterval(cooldownTimer)
    }, 1000)
  } catch {
    toast.add({ severity: 'error', summary: 'Error', detail: 'Could not resend code', life: 3000 })
  }
}

onUnmounted(() => {
  if (cooldownTimer) clearInterval(cooldownTimer)
})
onMounted(() => {
  // If arrived without an email (navigated directly), go back to forgot-password
  if (!email.value) router.replace('/forgot-password')
})
</script>

<template>
  <!-- ── The code ─────────────────────────────────────────────────────────── -->
  <AccountPage v-if="step === 'otp'" title="Enter reset code">
    <template #lead>
      We sent an 8-digit code to
      <strong class="font-semibold text-b-ink [overflow-wrap:anywhere]">{{ email }}</strong>
    </template>
    <form novalidate @submit.prevent="verifyOtp">
      <CodeBoxes ref="codeBoxes" v-model="otpDigits" :error="otpError" />
      <VBtn
        type="submit"
        color="primary"
        size="large"
        block
        class="mt-5"
        :disabled="otpLoading || otpValue.length < 8"
      >
        <AppIcon v-if="otpLoading" icon="progress_activity" size="18" class="mr-2 animate-spin" />
        {{ otpLoading ? 'Verifying…' : 'Verify code' }}
      </VBtn>
    </form>
    <template #footer>
      Didn't receive it?
      <button
        type="button"
        class="link tabular-nums"
        :disabled="resendCooldown > 0"
        @click="resendCode"
      >
        {{ resendCooldown > 0 ? `Resend in ${resendCooldown}s` : 'Resend code' }}
      </button>
    </template>
  </AccountPage>

  <!-- ── The new password ─────────────────────────────────────────────────── -->
  <AccountPage
    v-else-if="step === 'password'"
    title="Set new password"
    lead="Choose a strong password for your account."
  >
    <form class="flex flex-col gap-5" novalidate @submit.prevent="submitPassword">
      <AccountField
        id="new-password"
        v-model="newPassword"
        label="New password"
        type="password"
        placeholder="At least 8 characters"
        autocomplete="new-password"
        :error="pwError && !mismatch ? pwError : ''"
      />
      <AccountField
        id="confirm-password"
        v-model="confirmPw"
        label="Confirm password"
        type="password"
        autocomplete="new-password"
        :error="mismatch ? pwError : ''"
      />
      <VBtn type="submit" color="primary" size="large" block class="mt-1" :disabled="pwLoading">
        <AppIcon v-if="pwLoading" icon="progress_activity" size="18" class="mr-2 animate-spin" />
        {{ pwLoading ? 'Saving…' : 'Update password' }}
      </VBtn>
    </form>
  </AccountPage>

  <!-- ── Done ─────────────────────────────────────────────────────────────── -->
  <AccountPage
    v-else
    title="Password updated!"
    lead="Your new password has been saved. You can now sign in."
  >
    <template #before>
      <AppIcon icon="check_circle" size="32" class="mb-4 text-st-success" />
    </template>
    <VBtn to="/login" color="primary" size="large" block>Go to sign in</VBtn>
  </AccountPage>
</template>
