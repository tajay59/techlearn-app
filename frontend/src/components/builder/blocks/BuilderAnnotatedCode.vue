<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import ViewerAnnotatedCode from '@/components/viewer/blocks/ViewerAnnotatedCode.vue'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()
// The store replaces a block's settings on each change, so read them each time.
const p = computed(() => props.block.props as Record<string, any>)
</script>

<template>
  <ViewerAnnotatedCode
    :code="p.code"
    :language="p.language"
    :filename="p.filename"
    :theme="p.theme"
    :line-numbers="p.line_numbers !== false"
    :annotations="p.annotations"
    :annotation-style="p.annotation_style ?? 'sidebar'"
    :line-height="p.line_height"
  />
</template>
