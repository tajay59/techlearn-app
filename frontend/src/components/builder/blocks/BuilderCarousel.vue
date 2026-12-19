<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import ViewerCarousel from '@/components/viewer/blocks/ViewerCarousel.vue'
import { declaredProps } from '@/utils/blockProps'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()

const carouselProps = computed(() => declaredProps(ViewerCarousel, props.block.props))
</script>

<template>
  <ViewerCarousel
    v-bind="carouselProps"
    :bg-override="(block.style as any)?.backgroundColor || undefined"
  />
</template>
