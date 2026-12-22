<script setup lang="ts">
// One field for a code from the authenticator app, or a recovery code instead.
// Emits nothing on its own: the form around it submits.
import { computed, nextTick, ref, useId, watch } from 'vue'
import { appCodeProblem, recoveryCodeProblem } from '@/utils/secondFactor'

const props = withDefaults(
  defineProps<{
    error?: string
    allowRecovery?: boolean
    label?: string
  }>(),
  { error: '', allowRecovery: true, label: 'Code from your authenticator app' },
)

const code = defineModel<string>({ required: true })
const recovery = ref(false)
const own = ref('')
const input = ref<HTMLInputElement | null>(null)
const id = useId()

const message = computed(() => own.value || props.error)
watch(code, () => {
  own.value = ''
})

function focus() {
  input.value?.focus()
  input.value?.select()
}

/** Whether the code looks right. If not, says so and moves there. */
function check(): boolean {
  own.value = recovery.value ? recoveryCodeProblem(code.value) : appCodeProblem(code.value)
  if (own.value) focus()
  return !own.value
}

async function swap() {
  recovery.value = !recovery.value
  code.value = ''
  await nextTick()
  own.value = ''
  focus()
}

defineExpose({ focus, check })
</script>

<template>
  <div>
    <label :for="id" class="block text-sm font-medium text-gray-700">{{
      recovery ? 'Recovery code' : label
    }}</label>
    <!-- The key gives each kind its own element: browsers keep offering the
         keyboard and the autofill of the first one otherwise. -->
    <input
      :id="id"
      :key="recovery ? 'recovery' : 'app'"
      ref="input"
      v-model="code"
      type="text"
      :inputmode="recovery ? 'text' : 'numeric'"
      :autocomplete="recovery ? 'off' : 'one-time-code'"
      :maxlength="recovery ? 20 : 10"
      autocapitalize="characters"
      autocorrect="off"
      spellcheck="false"
      :aria-invalid="!!message"
      :aria-describedby="message ? `${id}-error` : undefined"
      class="mt-1 w-full rounded-lg border bg-white px-3 py-2.5 font-mono text-base tracking-widest text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
      :class="message ? 'border-red-600' : 'border-gray-500'"
    />
    <p
      :id="`${id}-error`"
      class="text-sm text-red-700"
      :class="message ? 'mt-1.5' : ''"
      role="alert"
    >
      {{ message }}
    </p>
    <button
      v-if="allowRecovery"
      type="button"
      class="mt-1 py-1 text-left text-sm font-medium text-blue-700 underline-offset-2 hover:underline"
      @click="swap"
    >
      {{ recovery ? 'Use a code from your app' : 'Use a recovery code instead' }}
    </button>
  </div>
</template>
