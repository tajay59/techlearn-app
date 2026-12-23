<script setup lang="ts">
import { computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import ViewerSerialMonitor from '@/components/viewer/blocks/ViewerSerialMonitor.vue'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()
// The store replaces a block's settings on each change, so read them each time.
const p = computed(() => props.block.props as Record<string, any>)
</script>

<template>
  <ViewerSerialMonitor
    :lines="p.lines"
    :baud-rate="p.baud_rate"
    :char-delay-ms="p.char_delay_ms"
    :line-delay-ms="p.line_delay_ms"
    :typewriter="p.typewriter !== false"
    :cursor-style="p.cursor_style ?? 'block'"
    :loop="!!p.loop"
    :auto-play="!!p.auto_play"
    :show-toolbar="p.show_toolbar !== false"
    :height="p.height"
    :theme="p.theme ?? 'dark'"
    :font-size="p.font_size"
  />
</template>
