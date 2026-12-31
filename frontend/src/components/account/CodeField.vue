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
    <label :for="id" class="mb-1.5 block text-[13px] font-medium text-b-ink2">{{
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
      class="h-12 w-full rounded-brand border bg-b-card px-4 font-mono text-[18px] tracking-[0.15em] text-b-ink"
      :class="message ? 'border-st-danger' : 'border-b-subtle'"
    />
    <p
      :id="`${id}-error`"
      class="flex items-start gap-1.5 text-[13px] leading-[1.45] text-st-danger"
      :class="{ 'mt-1.5': message }"
      role="alert"
    >
      <template v-if="message"
        ><AppIcon icon="error" size="16" class="mt-px" />{{ message }}</template
      >
    </p>
    <button
      v-if="allowRecovery"
      type="button"
      class="link mt-2 py-1 text-left text-[13px]"
      @click="swap"
    >
      {{ recovery ? 'Use a code from your app' : 'Use a recovery code instead' }}
    </button>
  </div>
</template>
