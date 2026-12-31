<script setup lang="ts">
// The logo: the brand-coloured square with a tick, and the name (design brief 3.7).
withDefaults(defineProps<{ size?: number; word?: boolean }>(), { size: 22, word: true })
</script>

<template>
  <span class="inline-flex items-center gap-2.5">
    <svg :width="size" :height="size" viewBox="0 0 22 22" aria-hidden="true" class="shrink-0">
      <rect x="1" y="1" width="20" height="20" rx="4" class="fill-brand" />
      <path
        d="M6 11 L10 15 L16 7"
        fill="none"
        class="stroke-brand-on"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
    </svg>
    <span v-if="word" class="display text-[15px] font-semibold text-b-ink">techlearn</span>
  </span>
</template>
