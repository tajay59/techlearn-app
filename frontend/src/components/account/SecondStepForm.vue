<script setup lang="ts">
// What follows a right password at sign-in: a code, or setting up the app for
// someone whose role needs it. The challenge lives only in this page's memory.
import { nextTick, onMounted, ref } from 'vue'
import AppSetup from './AppSetup.vue'
import CodeField from './CodeField.vue'
import RecoveryCodes from './RecoveryCodes.vue'
import { useAuthStore } from '@/stores/auth'
import { errorText, normaliseCode } from '@/utils/secondFactor'
import type { SecondStep } from '@/types/secondFactor'

const props = defineProps<{ step: SecondStep }>()
const emit = defineEmits<{
  done: [] // signed in
  restart: [message: string] // the password is needed again
}>()

const auth = useAuthStore()
const code = ref('')
const busy = ref(false)
const error = ref('')
const codes = ref<string[]>([])
const heading = ref<HTMLElement | null>(null)
const field = ref<InstanceType<typeof CodeField> | null>(null)
const setup = ref<InstanceType<typeof AppSetup> | null>(null)

onMounted(() => (field.value ? field.value.focus() : heading.value?.focus()))

async function send(typed: string) {
  busy.value = true
  error.value = ''
  try {
    if (props.step.second_step === 'code') {
      await auth.finishWithCode(props.step.challenge, typed)
      emit('done')
    } else {
      codes.value = await auth.finishWithSetup(props.step.challenge, typed)
    }
  } catch (err: any) {
    if (err?.response?.status === 401) {
      emit('restart', errorText(err, 'This sign-in has ended. Enter your password again.'))
      return
    }
    error.value = errorText(err, 'That didn’t work. Check your connection and try again.')
    await nextTick()
    if (field.value) field.value.focus()
    else setup.value?.focusCode()
  } finally {
    busy.value = false
  }
}

function submitCode() {
  if (!busy.value && field.value?.check()) send(normaliseCode(code.value))
}
</script>

<template>
  <RecoveryCodes
    v-if="codes.length"
    :codes="codes"
    done-label="I’ve saved them, continue"
    @done="emit('done')"
  />

  <div v-else-if="step.second_step === 'setup'">
    <h1 ref="heading" tabindex="-1" class="text-2xl font-bold text-gray-900 focus:outline-none">
      Set up two-step sign-in
    </h1>
    <p class="mb-5 mt-1 text-sm text-gray-700">
      Admins and editors sign in with a password and a code from an app. Set it up now to continue.
    </p>
    <AppSetup
      ref="setup"
      :step="step"
      :busy="busy"
      :error="error"
      submit-label="Turn on and sign in"
      @submit="send"
      @cancel="emit('restart', '')"
    />
  </div>

  <form v-else novalidate @submit.prevent="submitCode">
    <h1 class="text-2xl font-bold text-gray-900">Enter your code</h1>
    <p class="mb-5 mt-1 text-sm text-gray-700">
      Your password is right. Now open your authenticator app.
    </p>
    <CodeField ref="field" v-model="code" :error="error" />
    <button
      type="submit"
      :aria-disabled="busy"
      class="mt-5 w-full rounded-lg bg-gray-900 px-4 py-3 text-sm font-semibold text-white hover:bg-gray-700"
      :class="busy ? 'opacity-60' : ''"
    >
      {{ busy ? 'Checking…' : 'Sign in' }}
    </button>
    <button
      type="button"
      class="mt-2 w-full rounded-lg px-4 py-2.5 text-sm font-medium text-gray-700 hover:bg-gray-100"
      :disabled="busy"
      @click="emit('restart', '')"
    >
      Back
    </button>
    <p class="mt-4 text-sm text-gray-600">
      Lost your phone and your recovery codes? Ask an admin to reset your two-step sign-in.
    </p>
  </form>
</template>
