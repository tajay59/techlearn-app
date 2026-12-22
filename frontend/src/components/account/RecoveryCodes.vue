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
    <h2 ref="heading" tabindex="-1" class="text-lg font-semibold text-gray-900 focus:outline-none">
      Save your recovery codes
    </h2>
    <p class="mt-1 text-sm text-gray-700">
      If you lose your phone, one of these codes lets you sign in. Each works once. Keep them
      somewhere other than your phone: they are shown only now.
    </p>
    <ul
      class="my-4 grid grid-cols-1 gap-x-6 gap-y-1.5 rounded-lg border border-gray-200 bg-gray-50 p-4 font-mono text-base text-gray-900 min-[380px]:grid-cols-2"
    >
      <li v-for="code in codes" :key="code">{{ code }}</li>
    </ul>
    <div class="flex flex-wrap gap-2">
      <button
        type="button"
        class="rounded-lg border border-gray-400 bg-white px-4 py-2 text-sm font-medium text-gray-900 hover:bg-gray-50"
        @click="copy"
      >
        Copy
      </button>
      <button
        type="button"
        class="rounded-lg border border-gray-400 bg-white px-4 py-2 text-sm font-medium text-gray-900 hover:bg-gray-50"
        @click="download"
      >
        Download
      </button>
    </div>
    <p class="mt-2 min-h-5 text-sm text-gray-600" role="status">{{ message }}</p>
    <button
      type="button"
      class="mt-3 rounded-lg bg-gray-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-gray-700"
      @click="emit('done')"
    >
      {{ doneLabel }}
    </button>
  </div>
</template>
