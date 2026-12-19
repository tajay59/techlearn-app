<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import ViewerHero from '@/components/viewer/blocks/ViewerHero.vue'
import { declaredProps } from '@/utils/blockProps'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()

const heroProps = computed(() => declaredProps(ViewerHero, props.block.props))
</script>

<template>
  <ViewerHero
    v-bind="heroProps"
    :bg-override="(block.style as any)?.backgroundColor || undefined"
  />
</template>
