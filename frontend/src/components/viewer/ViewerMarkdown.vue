<script setup lang="ts">
import { computed } from 'vue'
import { renderMarkdown } from '@/utils/markdown'

const props = defineProps<{ text: string; alignment?: string }>()

// Sanitised, and escaped if sanitising isn't possible (Security model TH-13).
const html = computed(() => renderMarkdown(props.text))
</script>

<template>
  <div
    class="prose-content"
    :class="{
      'text-center': alignment === 'center',
      'text-right': alignment === 'right',
    }"
    v-html="html"
  />
</template>

<style scoped>
.prose-content {
  color: #374151;
  line-height: 1.75;
  font-size: 1rem;
}
.prose-content :deep(p) {
  margin: 0 0 1em;
}
.prose-content :deep(p:last-child) {
  margin-bottom: 0;
}
.prose-content :deep(strong) {
  font-weight: 600;
  color: #111827;
}
.prose-content :deep(em) {
  font-style: italic;
}
.prose-content :deep(a) {
  color: #2563eb;
  text-decoration: underline;
  text-underline-offset: 2px;
}
.prose-content :deep(a:hover) {
  color: #1d4ed8;
}
.prose-content :deep(code) {
  background: #f3f4f6;
  padding: 0.1em 0.35em;
  border-radius: var(--chip-radius);
  font-size: 0.875em;
  font-family: var(--font-mono);
}
.prose-content :deep(ul),
.prose-content :deep(ol) {
  margin: 0.75em 0;
  padding-left: 1.5em;
}
.prose-content :deep(ul) {
  list-style-type: disc;
}
.prose-content :deep(ol) {
  list-style-type: decimal;
}
.prose-content :deep(li) {
  margin: 0.25em 0;
}
.prose-content :deep(blockquote) {
  border-left: 3px solid #e5e7eb;
  margin: 1em 0;
  padding: 0.25em 1em;
  color: #6b7280;
  font-style: italic;
}
.prose-content :deep(h1),
.prose-content :deep(h2),
.prose-content :deep(h3),
.prose-content :deep(h4) {
  font-weight: 700;
  color: #111827;
  margin: 1.25em 0 0.5em;
}
.prose-content :deep(hr) {
  border: none;
  border-top: 1px solid #e5e7eb;
  margin: 1.5em 0;
}
</style>
