<script setup lang="ts">
import { computed } from 'vue'
import { safeLink } from '@/utils/safeUrl'
import type { AnyBlock } from '@/types/tutorial'
import { useThemeColour } from '@/composables/useThemeColour'

const props = defineProps<{ block: AnyBlock }>()

const p = computed(() => props.block.props as Record<string, any>)
const colour = useThemeColour()

const wrapperClass = computed(() => {
  if (p.value.block) return 'w-full'
  const a = p.value.alignment ?? 'left'
  if (a === 'center') return 'flex justify-center'
  if (a === 'right')  return 'flex justify-end'
  return 'flex justify-start'
})
</script>

<template>
  <div :class="wrapperClass">
    <VBtn
      :variant="p.variant || 'elevated'"
      :color="colour(p.color)"
      :size="p.size || 'default'"
      :rounded="p.rounded || undefined"
      :elevation="p.elevation ?? undefined"
      :block="p.block || false"
      :href="p.action_type === 'url' ? safeLink(p.url) : undefined"
      :target="p.action_type === 'url' && p.new_tab ? '_blank' : undefined"
    >
      <template v-if="p.icon_start" #prepend>
        <AppIcon :icon="p.icon_start" class="text-[18px]" />
      </template>

      {{ p.label || 'Button' }}

      <template v-if="p.icon_end" #append>
        <AppIcon :icon="p.icon_end" class="text-[18px]" />
      </template>
    </VBtn>
  </div>
</template>
