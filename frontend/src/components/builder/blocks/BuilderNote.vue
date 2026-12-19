<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import ViewerNote from '@/components/viewer/blocks/ViewerNote.vue'
import { declaredProps } from '@/utils/blockProps'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()

const noteProps = computed(() => declaredProps(ViewerNote, props.block.props))
</script>

<template>
  <ViewerNote
    v-bind="noteProps"
    :bg-override="(block.style as any)?.backgroundColor || undefined"
  />
</template>
