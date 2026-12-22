<script setup lang="ts">
// Tells the author, as they type, that the page-tree check on save will refuse
// this address (Security model TH-61; rules in utils/safeUrl.ts).
import { computed } from 'vue'
import { isHttps, isSafeFile, isSafeLink, videoEmbed } from '@/utils/safeUrl'

const props = defineProps<{
  value?: unknown
  kind: 'link' | 'file' | 'video' | 'frame'
}>()

const message = computed(() => {
  const v = typeof props.value === 'string' ? props.value.trim() : ''
  if (!v) return ''
  if (props.kind === 'video') {
    return videoEmbed(v)
      ? ''
      : "Only YouTube and Vimeo videos can be embedded. The tutorial won't save with this address."
  }
  if (props.kind === 'file') {
    return isSafeFile(v)
      ? ''
      : "Files must come from an https:// address or this site (/…). The tutorial won't save with this one."
  }
  if (props.kind === 'frame') {
    return isHttps(v) ? '' : "Use an https:// address. The tutorial won't save with this one."
  }
  return isSafeLink(v)
    ? ''
    : "Links must start with https:// or / (a page on this site). The tutorial won't save with this one."
})
</script>

<template>
  <p v-if="message" role="alert" class="text-st-danger text-[11px] leading-snug mt-1">
    {{ message }}
  </p>
</template>
