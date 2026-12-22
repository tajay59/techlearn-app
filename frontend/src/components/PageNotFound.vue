<script setup lang="ts">
import { onMounted } from 'vue'
import SiteNav from '@/components/SiteNav.vue'
import { setPageMeta } from '@/utils/pageMeta'

// Shown for an address that doesn't exist, and for a tutorial that doesn't
// exist or isn't published (APD F-3).
const props = defineProps<{ tutorial?: boolean; path: string }>()

onMounted(() => {
  setPageMeta(`${props.tutorial ? 'Tutorial' : 'Page'} not found · techlearn`)
})
</script>

<template>
  <div class="min-h-screen bg-b-surface font-sans text-b-ink">
    <SiteNav />
    <section class="max-w-content mx-auto px-4 sm:px-5 md:px-7 py-16 md:py-24">
      <h1 class="display text-[26px] sm:text-[32px] leading-[1.15] font-semibold max-w-[560px]">
        {{ tutorial ? 'That tutorial isn’t available.' : 'There’s no page at this address.' }}
      </h1>
      <p class="text-[16px] leading-[1.55] text-b-muted mt-4 max-w-[560px]">
        {{
          tutorial
            ? 'It may not be published yet, or its address may have changed.'
            : 'The link may be old or mistyped.'
        }}
        You can search for it, or pick a tutorial from the list.
      </p>
      <p class="font-mono text-[12px] text-b-muted mt-4 max-w-[560px] break-all">{{ path }}</p>
      <div class="mt-8 flex flex-wrap gap-3">
        <RouterLink
          to="/learn"
          class="px-[18px] py-2.5 rounded-brand text-white text-[13.5px] font-semibold no-underline border border-transparent"
          :style="{ background: 'var(--brand-primary)' }"
          >Browse tutorials</RouterLink
        >
        <RouterLink
          to="/search"
          class="px-[18px] py-2.5 rounded-brand bg-b-card text-b-ink text-[13.5px] font-semibold border border-b-border no-underline hover:border-b-border2 transition-colors"
          >Search</RouterLink
        >
        <RouterLink
          to="/"
          class="px-[18px] py-2.5 rounded-brand bg-b-card text-b-ink text-[13.5px] font-semibold border border-b-border no-underline hover:border-b-border2 transition-colors"
          >Go to the home page</RouterLink
        >
      </div>
    </section>
  </div>
</template>
