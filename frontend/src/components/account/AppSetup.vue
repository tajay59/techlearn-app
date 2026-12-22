<script setup lang="ts">
// Setting up an authenticator app: the QR code, the same secret as text, and
// the first code, which proves that the app works before anything changes.
import { computed, ref } from 'vue'
import CodeField from './CodeField.vue'
import QrCode from './QrCode.vue'
import { normaliseCode } from '@/utils/secondFactor'
import type { SecondStep } from '@/types/secondFactor'

const props = defineProps<{ step: SecondStep; busy: boolean; error: string; submitLabel: string }>()
const emit = defineEmits<{ submit: [code: string]; cancel: [] }>()

const code = ref('')
const field = ref<InstanceType<typeof CodeField> | null>(null)
const copied = ref('')

// Groups of four are easier to type over
const secretText = computed(() => props.step.secret?.match(/.{1,4}/g)?.join(' ') ?? '')

async function copySecret() {
  try {
    await navigator.clipboard.writeText(props.step.secret ?? '')
    copied.value = 'Key copied.'
  } catch {
    copied.value = 'Copying didn’t work. Select the key and copy it yourself.'
  }
}

function submit() {
  if (!props.busy && field.value?.check()) emit('submit', normaliseCode(code.value))
}

defineExpose({ focusCode: () => field.value?.focus() })
</script>

<template>
  <form class="space-y-5" novalidate @submit.prevent="submit">
    <ol class="list-decimal space-y-5 pl-5 text-sm text-gray-700">
      <li>
        Open an authenticator app on your phone, such as Google Authenticator, Microsoft
        Authenticator or 2FAS. Install one first if you have none.
      </li>
      <li>
        Scan this QR code with the app.
        <QrCode
          v-if="step.otpauth_uri"
          :text="step.otpauth_uri"
          label="QR code for your authenticator app. The same key follows as text."
          class="mt-3 h-48 w-48 rounded-lg border border-gray-200"
        />
        <p class="mt-3">Can’t scan it? Type this key into the app:</p>
        <p class="mt-1 select-all break-words font-mono text-sm text-gray-900" data-test="secret">
          {{ secretText }}
        </p>
        <button
          type="button"
          class="py-1 text-sm font-medium text-blue-700 underline-offset-2 hover:underline"
          @click="copySecret"
        >
          Copy the key
        </button>
        <p class="text-sm text-gray-600" role="status">{{ copied }}</p>
      </li>
      <li>
        <CodeField
          ref="field"
          v-model="code"
          :error="error"
          :allow-recovery="false"
          label="Enter the 6-digit code the app shows"
        />
      </li>
    </ol>

    <div class="flex flex-wrap gap-2">
      <button
        type="submit"
        :aria-disabled="busy"
        class="rounded-lg bg-gray-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-gray-700"
        :class="busy ? 'opacity-60' : ''"
      >
        {{ busy ? 'Checking…' : submitLabel }}
      </button>
      <button
        type="button"
        class="rounded-lg px-4 py-2.5 text-sm font-medium text-gray-700 hover:bg-gray-100"
        :disabled="busy"
        @click="emit('cancel')"
      >
        Cancel
      </button>
    </div>
  </form>
</template>
