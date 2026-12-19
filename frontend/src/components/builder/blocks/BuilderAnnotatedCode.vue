<script setup lang="ts">
import type { AnyBlock } from '@/types/tutorial'
import ViewerAnnotatedCode from '@/components/viewer/blocks/ViewerAnnotatedCode.vue'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()
const p = props.block.props as Record<string, any>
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
