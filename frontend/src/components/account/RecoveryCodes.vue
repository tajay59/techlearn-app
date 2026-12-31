<script setup lang="ts">
// Recovery codes, shown once. The server keeps only their hashes.
import { onMounted, ref } from 'vue'

const props = defineProps<{ codes: string[]; doneLabel: string }>()
const emit = defineEmits<{ done: [] }>()

const heading = ref<HTMLElement | null>(null)
const message = ref('')

// The form that was here is gone, so say what came instead
onMounted(() => heading.value?.focus())

async function copy() {
  try {
    await navigator.clipboard.writeText(props.codes.join('\n'))
    message.value = 'Codes copied.'
  } catch {
    message.value = 'Copying didn’t work. Download them, or write them down.'
  }
}

function download() {
  const text = [
    `TechLearn recovery codes, made on ${new Date().toLocaleDateString('en-GB', { dateStyle: 'long' })}`,
    'Each code works once, in place of a code from your authenticator app.',
    '',
    ...props.codes,
    '',
  ].join('\r\n')
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob([text], { type: 'text/plain' }))
  link.download = 'techlearn-recovery-codes.txt'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 10_000)
  message.value = 'Codes downloaded.'
}
</script>

<template>
  <div>
    <h2
      ref="heading"
      tabindex="-1"
      class="display text-[20px] font-semibold leading-[1.3] text-b-ink"
    >
      Save your recovery codes
    </h2>
    <p class="mt-1.5 text-[14px] leading-[1.55] text-b-muted">
      If you lose your phone, one of these codes lets you sign in. Each works once. Keep them
      somewhere other than your phone: they are shown only now.
    </p>
    <ul
      class="my-4 grid grid-cols-1 gap-x-6 gap-y-1.5 rounded-brand border border-b-border bg-b-surface p-4 font-mono text-[15px] text-b-ink min-[380px]:grid-cols-2"
    >
      <li v-for="code in codes" :key="code">{{ code }}</li>
    </ul>
    <div class="flex flex-wrap gap-2">
      <VBtn variant="outlined" class="!border-b-border2" @click="copy">Copy</VBtn>
      <VBtn variant="outlined" class="!border-b-border2" @click="download">Download</VBtn>
    </div>
    <p class="mt-2 min-h-5 text-[13px] text-b-muted" role="status">{{ message }}</p>
    <VBtn color="primary" class="mt-3" @click="emit('done')">{{ doneLabel }}</VBtn>
  </div>
</template>
