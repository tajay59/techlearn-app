<script setup lang="ts">
// Draws a QR code in the page itself: the text holds a secret, so it goes to
// no other service. Dark on white in every theme, or some cameras can't read it.
import { computed } from 'vue'
import { encodeQR } from 'qr'

const props = defineProps<{ text: string; label: string }>()

const QUIET = 4 // modules of white around it, as the standard asks
const modules = computed(() => encodeQR(props.text, 'raw', { border: QUIET }))
const path = computed(() =>
  modules.value
    .flatMap((row, y) => row.map((dark, x) => (dark ? `M${x} ${y}h1v1h-1z` : '')))
    .join(''),
)
</script>

<template>
  <svg
    role="img"
    :aria-label="label"
    :viewBox="`0 0 ${modules.length} ${modules.length}`"
    shape-rendering="crispEdges"
    xmlns="http://www.w3.org/2000/svg"
  >
    <rect width="100%" height="100%" fill="#ffffff" />
    <path :d="path" fill="#000000" />
  </svg>
</template>
