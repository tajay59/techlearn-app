<script setup lang="ts">
// The eight boxes for a code from an e-mail. Typing moves on, Backspace in an
// empty box moves back, and a pasted code fills them all.
import { nextTick, ref } from 'vue'

const LENGTH = 8

const digits = defineModel<string[]>({ required: true })
defineProps<{ disabled?: boolean; error?: string }>()
const emit = defineEmits<{ complete: [] }>()

const boxes = ref<HTMLInputElement[]>([])
const focus = (i = 0) => nextTick(() => boxes.value[i]?.focus())
defineExpose({ focus })

function set(changed: string[]) {
  digits.value = changed
  if (changed.every(d => d !== '')) emit('complete')
}

function onInput(i: number, e: Event) {
  const box = e.target as HTMLInputElement
  const typed = box.value.replace(/\D/g, '').slice(-1)
  box.value = typed // a letter doesn't stay in the box
  if (typed && i < LENGTH - 1) focus(i + 1)
  set(digits.value.map((d, j) => (j === i ? typed : d)))
}

function onBackspace(i: number) {
  if (!digits.value[i] && i > 0) focus(i - 1)
}

function onPaste(e: ClipboardEvent) {
  e.preventDefault()
  const pasted = (e.clipboardData?.getData('text') ?? '').replace(/\D/g, '').slice(0, LENGTH)
  focus(Math.min(pasted.length, LENGTH - 1))
  set(digits.value.map((d, i) => pasted[i] ?? d))
}
</script>

<template>
  <div>
    <div role="group" aria-label="8-digit code" class="flex gap-1.5 sm:gap-2" @paste="onPaste">
      <input
        v-for="(digit, i) in digits"
        :key="i"
        ref="boxes"
        :value="digit"
        type="text"
        inputmode="numeric"
        maxlength="1"
        :autocomplete="i ? 'off' : 'one-time-code'"
        :disabled="disabled"
        :aria-label="`Digit ${i + 1}`"
        :aria-invalid="!!error"
        class="h-12 w-0 min-w-0 flex-1 rounded-chip border bg-b-card text-center font-mono text-[20px] font-medium tabular-nums text-b-ink disabled:text-b-faint"
        :class="[error ? 'border-st-danger' : 'border-b-subtle', { 'mr-1.5 sm:mr-2': i === 3 }]"
        @input="onInput(i, $event)"
        @keydown.backspace="onBackspace(i)"
      />
    </div>
    <p
      class="flex items-start gap-1.5 text-[13px] leading-[1.45] text-st-danger"
      :class="{ 'mt-2': error }"
      role="alert"
    >
      <template v-if="error"><AppIcon icon="error" size="16" class="mt-px" />{{ error }}</template>
    </p>
  </div>
</template>
