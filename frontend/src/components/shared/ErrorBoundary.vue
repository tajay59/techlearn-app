<script setup lang="ts">
import { ref, onErrorCaptured } from 'vue'

const error = ref<Error | null>(null)
const info  = ref<string>('')

onErrorCaptured((err, _instance, errorInfo) => {
  error.value = err instanceof Error ? err : new Error(String(err))
  info.value  = errorInfo
  return false // stop propagation
})

function reset() {
  error.value = null
  info.value  = ''
}
</script>

<template>
  <slot v-if="!error" />
  <div v-else class="flex flex-col gap-3 p-4">
    <div class="flex items-start gap-2 rounded-lg bg-red-50 border border-red-200 p-3">
      <AppIcon icon="error" class="text-red-400 text-[18px] shrink-0 mt-0.5" />
      <div class="min-w-0">
        <p class="text-xs font-semibold text-red-700">Panel crashed</p>
        <p class="text-[11px] text-red-500 font-mono break-all mt-0.5">{{ error.message }}</p>
      </div>
    </div>
    <slot name="fallback" :error="error" :info="info" />
    <button
      class="w-full py-1.5 rounded-lg border border-gray-200 text-xs text-gray-500 hover:bg-gray-50 transition-colors"
      @click="reset"
    >
      Try again
    </button>
  </div>
</template>
