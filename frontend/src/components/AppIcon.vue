<script setup lang="ts">
import { Icon } from '@iconify/vue'

defineProps<{
  icon: string
  size?: string | number
}>()
</script>

<template>
  <Icon
    :icon="`material-symbols:${icon.replace(/_/g, '-')}`"
    :width="size ? `${size}px` : '1em'"
    :height="size ? `${size}px` : '1em'"
    class="app-icon"
  />
</template>

<style scoped>
.app-icon {
  display: inline-flex;
  vertical-align: middle;
  flex-shrink: 0;
}
</style>
