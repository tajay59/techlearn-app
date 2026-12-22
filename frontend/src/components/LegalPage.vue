<script setup lang="ts">
// The layout the Terms of Use and the Privacy Policy share.
import { onMounted } from 'vue'
import { setPageMeta } from '@/utils/pageMeta'
import SiteNav from '@/components/SiteNav.vue'
import SiteFooter from '@/components/SiteFooter.vue'

const props = defineProps<{ title: string; description: string; updated: string }>()

onMounted(() => setPageMeta(`${props.title} · techlearn`, props.description))
</script>

<template>
  <div class="min-h-screen bg-b-surface font-sans text-b-ink">
    <SiteNav />

    <article class="max-w-content mx-auto px-4 sm:px-5 md:px-7 py-12">
      <h1 class="display text-[32px] font-semibold text-b-ink mb-2">{{ title }}</h1>
      <div class="text-[13px] text-b-muted">Last updated {{ updated }}</div>
      <slot />
    </article>

    <SiteFooter />
  </div>
</template>

<style scoped>
:slotted(p),
:slotted(ul) {
  max-width: 68ch;
  margin-top: 0.75rem;
  font-size: 15px;
  line-height: 1.65;
}
:slotted(h2) {
  margin-top: 2.25rem;
  font-size: 19px;
  font-weight: 600;
}
:slotted(ul) {
  padding-left: 1.25rem;
  list-style: disc;
}
:slotted(li + li) {
  margin-top: 0.4rem;
}
:slotted(a) {
  text-decoration: underline;
  text-underline-offset: 2px;
  overflow-wrap: anywhere;
}
</style>
