<script setup lang="ts">
import { ref, onErrorCaptured } from 'vue'

const error = ref<Error | null>(null)
const info = ref<string>('')

onErrorCaptured((err, _instance, errorInfo) => {
  error.value = err instanceof Error ? err : new Error(String(err))
  info.value = errorInfo
  return false // stop propagation
})

function reset() {
  error.value = null
  info.value = ''
}
</script>

<template>
  <slot v-if="!error" />
  <div v-else class="flex flex-col gap-3 p-4">
    <div class="rounded-brand bg-st-danger-tint p-3 text-st-danger" role="alert">
      <p class="text-[13.5px] font-semibold">Panel crashed</p>
      <p class="mt-1 break-all font-mono text-[12px] leading-5">{{ error.message }}</p>
    </div>
    <slot name="fallback" :error="error" :info="info" />
    <button type="button" class="btn w-full" @click="reset">Try again</button>
  </div>
</template>
