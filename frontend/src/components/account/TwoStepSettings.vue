<script setup lang="ts">
// The profile's part on two-step sign-in (PRD ACC-10): turn it on, move to
// another app, make new recovery codes, turn it off.
import { computed, nextTick, onMounted, ref, useId } from 'vue'
import api from '@/composables/useApi'
import AppSetup from './AppSetup.vue'
import CodeField from './CodeField.vue'
import RecoveryCodes from './RecoveryCodes.vue'
import { errorText, normaliseCode } from '@/utils/secondFactor'
import type { SecondFactorStatus, SecondStep } from '@/types/secondFactor'

type Action = 'setup' | 'recovery-codes' | 'disable'

const FEW = 3

const status = ref<SecondFactorStatus | null>(null)
const failed = ref(false)
const action = ref<Action | null>(null)
const password = ref('')
const code = ref('')
const busy = ref(false)
const error = ref('')
const step = ref<SecondStep | null>(null)
const codes = ref<string[]>([])
const said = ref('')

const id = useId()
const title = ref<HTMLElement | null>(null)
const passField = ref<HTMLInputElement | null>(null)
const codeField = ref<InstanceType<typeof CodeField> | null>(null)
const setup = ref<InstanceType<typeof AppSetup> | null>(null)

const few = computed(() => !!status.value?.enabled && status.value.recovery_codes_left <= FEW)
const since = computed(() =>
  status.value?.enrolled_at
    ? new Date(status.value.enrolled_at).toLocaleDateString('en-GB', { dateStyle: 'long' })
    : '',
)
const left = computed(() => {
  const n = status.value?.recovery_codes_left ?? 0
  if (n === 0) return 'You have no recovery codes left.'
  return n === 1 ? 'You have 1 recovery code left.' : `You have ${n} recovery codes left.`
})
const actions = computed<{ on: Action; text: string }[]>(() => {
  if (!status.value?.enabled) return [{ on: 'setup', text: 'Turn on' }]
  const all: { on: Action; text: string }[] = [
    { on: 'recovery-codes', text: 'New recovery codes' },
    { on: 'setup', text: 'Use another app or phone' },
  ]
  return status.value.required ? all : [...all, { on: 'disable', text: 'Turn off' }]
})

const SUBMIT: Record<Action, string> = {
  setup: 'Continue',
  'recovery-codes': 'Make new codes',
  disable: 'Turn off',
}
const explain = computed(() => {
  if (action.value === 'recovery-codes') return 'The codes you have now stop working.'
  if (action.value === 'disable')
    return 'After this, your password alone signs you in. Your recovery codes stop working.'
  return status.value?.enabled
    ? 'Your present app keeps working until the new one is set up. Then your other devices are signed out, and you get new recovery codes.'
    : 'Your other devices are signed out once it is on.'
})

async function load() {
  failed.value = false
  try {
    status.value = (await api.get<SecondFactorStatus>('/auth/second-factor')).data
  } catch {
    failed.value = true
  }
}
onMounted(load)

async function begin(what: Action) {
  action.value = what
  password.value = code.value = error.value = said.value = ''
  await nextTick()
  passField.value?.focus()
}

async function close(message = '') {
  action.value = step.value = null
  codes.value = []
  password.value = code.value = error.value = ''
  said.value = message
  await nextTick()
  title.value?.focus()
}

async function prove() {
  if (busy.value || !action.value) return
  error.value = ''
  if (!password.value) {
    error.value = 'Enter your password.'
    passField.value?.focus()
    return
  }
  if (status.value?.enabled && !codeField.value?.check()) return
  busy.value = true
  try {
    const body = {
      password: password.value,
      code: status.value?.enabled ? normaliseCode(code.value) : null,
    }
    const res = await api.post(`/auth/second-factor/${action.value}`, body)
    password.value = code.value = ''
    if (action.value === 'setup') {
      step.value = res.data
      await nextTick()
      setup.value?.focusCode()
    } else if (action.value === 'recovery-codes') {
      codes.value = res.data.recovery_codes
      await load()
    } else {
      await load()
      await close('Two-step sign-in is off.')
    }
  } catch (err) {
    error.value = errorText(err, 'That didn’t work. Check your connection and try again.')
    await nextTick()
    passField.value?.focus()
  } finally {
    busy.value = false
  }
}

async function confirm(typed: string) {
  busy.value = true
  error.value = ''
  try {
    const res = await api.post('/auth/second-factor/confirm', {
      challenge: step.value!.challenge,
      code: typed,
    })
    codes.value = res.data.recovery_codes
    step.value = null
    await load()
  } catch (err: any) {
    const text = errorText(err, 'That didn’t work. Check your connection and try again.')
    if (err?.response?.status === 409) {
      // the setup is over
      await close(text)
      return
    }
    error.value = text
    await nextTick()
    setup.value?.focusCode()
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section :aria-labelledby="`${id}-title`">
    <h2
      :id="`${id}-title`"
      ref="title"
      tabindex="-1"
      class="font-semibold text-gray-900 focus:outline-none"
    >
      Two-step sign-in
    </h2>
    <p class="text-sm text-gray-700" role="status">{{ said }}</p>

    <RecoveryCodes
      v-if="codes.length"
      class="mt-4 max-w-md"
      :codes="codes"
      done-label="I’ve saved them"
      @done="close('Your new recovery codes are in use.')"
    />

    <AppSetup
      v-else-if="step"
      ref="setup"
      class="mt-4 max-w-md"
      :step="step"
      :busy="busy"
      :error="error"
      :submit-label="status?.enabled ? 'Use this app' : 'Turn on'"
      @submit="confirm"
      @cancel="close()"
    />

    <form v-else-if="action" class="mt-3 max-w-md space-y-4" novalidate @submit.prevent="prove">
      <p class="text-sm text-gray-700">{{ explain }}</p>
      <div>
        <label :for="`${id}-password`" class="block text-sm font-medium text-gray-700"
          >Your password</label
        >
        <input
          :id="`${id}-password`"
          ref="passField"
          v-model="password"
          type="password"
          autocomplete="current-password"
          :aria-describedby="error ? `${id}-error` : undefined"
          class="mt-1 w-full rounded-lg border border-gray-500 bg-white px-3 py-2.5 text-base text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>
      <CodeField v-if="status?.enabled" ref="codeField" v-model="code" />
      <p :id="`${id}-error`" class="text-sm text-red-700" role="alert">{{ error }}</p>
      <div class="flex flex-wrap gap-2">
        <button
          type="submit"
          :aria-disabled="busy"
          class="rounded-lg px-4 py-2.5 text-sm font-semibold text-white"
          :class="[
            action === 'disable' ? 'bg-red-700 hover:bg-red-800' : 'bg-gray-900 hover:bg-gray-700',
            busy ? 'opacity-60' : '',
          ]"
        >
          {{ busy ? 'Checking…' : SUBMIT[action] }}
        </button>
        <button
          type="button"
          class="rounded-lg px-4 py-2.5 text-sm font-medium text-gray-700 hover:bg-gray-100"
          :disabled="busy"
          @click="close()"
        >
          Cancel
        </button>
      </div>
    </form>

    <p v-else-if="failed" class="mt-1 text-sm text-red-700" role="alert">
      Couldn’t load this part.
      <button type="button" class="font-medium underline" @click="load">Try again</button>
    </p>

    <template v-else-if="status">
      <p class="mt-1 max-w-prose text-sm text-gray-600">
        <template v-if="status.enabled">
          On since {{ since }}. You sign in with your password and a code from your authenticator
          app.
          {{ few ? '' : left }}
        </template>
        <template v-else
          >Off. Turn it on to sign in with your password and a code from an app on your
          phone.</template
        >
      </p>
      <p
        v-if="few"
        class="mt-3 max-w-prose rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900"
      >
        {{ left }} Make new ones now, so that you can still sign in if you lose your phone.
      </p>
      <div class="mt-4 flex flex-wrap gap-2">
        <button
          v-for="b in actions"
          :key="b.on"
          type="button"
          class="rounded-lg border border-gray-400 bg-white px-4 py-2 text-sm font-medium text-gray-900 hover:bg-gray-50"
          @click="begin(b.on)"
        >
          {{ b.text }}
        </button>
      </div>
      <p v-if="status.enabled && status.required" class="mt-3 text-sm text-gray-600">
        Admins and editors can’t turn it off.
      </p>
    </template>
  </section>
</template>
