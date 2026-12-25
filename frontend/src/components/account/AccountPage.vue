<script setup lang="ts">
// The frame of the pages that sign people in (design brief 6): the logo, one
// card, and below it the way to the page's neighbour.
import SiteLogo from '@/components/SiteLogo.vue'

defineProps<{ title?: string; lead?: string }>()
</script>

<template>
  <!-- Near the top rather than in the middle, so nothing jumps as errors appear
       and a phone's keyboard leaves the fields in view -->
  <div
    class="flex min-h-dvh flex-col items-center bg-b-surface px-4 pt-8 pb-10 font-sans text-b-ink sm:pt-[clamp(40px,11vh,112px)]"
  >
    <RouterLink
      to="/"
      aria-label="techlearn home page"
      class="flex min-h-11 items-center rounded-brand px-2 no-underline"
    >
      <SiteLogo :size="26" />
    </RouterLink>

    <div
      class="mt-4 w-full max-w-[420px] rounded-brand border border-b-border bg-b-card p-5 sm:mt-6 sm:p-8"
    >
      <slot name="before" />
      <header v-if="title" class="mb-6">
        <h1 class="display text-[24px] font-semibold leading-[1.2] text-b-ink sm:text-[28px]">
          {{ title }}
        </h1>
        <p v-if="lead || $slots.lead" class="mt-2 text-[14px] leading-[1.55] text-b-muted">
          <slot name="lead">{{ lead }}</slot>
        </p>
      </header>
      <slot />
    </div>

    <p v-if="$slots.footer" class="mt-5 text-center text-[14px] text-b-muted">
      <slot name="footer" />
    </p>
  </div>
</template>
