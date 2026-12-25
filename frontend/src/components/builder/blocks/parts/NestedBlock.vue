<script setup lang="ts">
// A block inside a tab or an accordion item, with its two buttons: they show on
// hover, and when the keyboard reaches them.
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import ViewerBlock from '@/components/viewer/ViewerBlock.vue'

defineProps<{ child: AnyBlock; preview: boolean }>()
const emit = defineEmits<{ edit: []; remove: [] }>()
const builder = useBuilderStore()
</script>

<template>
  <div class="group/nested relative">
    <ViewerBlock :block="child" :tutorial-id="builder.tutorialId ?? ''" />
    <template v-if="!preview">
      <div
        class="pointer-events-none absolute -inset-1 rounded-brand border-2 border-brand opacity-0 group-focus-within/nested:opacity-100 group-hover/nested:opacity-100"
      />
      <div
        class="absolute right-0 top-0 z-10 flex rounded-chip bg-brand font-sans text-brand-on opacity-0 focus-within:opacity-100 group-hover/nested:opacity-100"
      >
        <button
          type="button"
          class="grid size-7 cursor-pointer place-items-center rounded-chip outline-brand-on outline-offset-[-3px] hover:bg-brand-on/15"
          title="Edit nested block"
          @click.stop="emit('edit')"
        >
          <AppIcon icon="edit" size="16" />
        </button>
        <button
          type="button"
          class="grid size-7 cursor-pointer place-items-center rounded-chip outline-brand-on outline-offset-[-3px] hover:bg-brand-on/15"
          title="Remove nested block"
          @click.stop="emit('remove')"
        >
          <AppIcon icon="close" size="16" />
        </button>
      </div>
    </template>
  </div>
</template>
