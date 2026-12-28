<script setup lang="ts">
// Part of the app shell itself: a file loaded on demand would be missing too.
import { partMissing } from '@/utils/newVersion'

const reload = () => location.reload()
</script>

<template>
  <div role="status">
    <div
      v-if="partMissing"
      class="fixed inset-x-4 bottom-4 z-[3000] mx-auto flex max-w-xl flex-wrap items-center gap-x-4 gap-y-3 rounded-brand border border-b-border bg-b-card p-4 text-[14px] text-b-ink shadow-lg"
    >
      <p class="min-w-0 flex-1 basis-60">
        Part of this page couldn’t be loaded. TechLearn may have been updated: reload the page to
        get the new version.
      </p>
      <div class="flex gap-2">
        <button type="button" class="act act-main" @click="reload">Reload</button>
        <button type="button" class="act" @click="partMissing = false">Not now</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.act {
  min-height: 44px;
  padding: 0 16px;
  border: 1px solid var(--b-border-2);
  border-radius: var(--brand-radius);
  background: var(--b-card);
  color: var(--b-ink);
  font-size: 13.5px;
  font-weight: 600;
}
.act:hover {
  background: var(--b-surface);
}
.act-main,
.act-main:hover {
  border-color: transparent;
  background: var(--brand-primary);
  color: var(--b-card);
}
.act:focus-visible {
  outline: 2px solid var(--b-ink);
  outline-offset: 2px;
}
</style>
