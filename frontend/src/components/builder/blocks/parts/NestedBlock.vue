<script setup lang="ts">
// A block inside a tab or an accordion item, with its buttons: they show on
// hover, and when the keyboard reaches them.
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import ViewerBlock from '@/components/viewer/ViewerBlock.vue'

defineProps<{ child: AnyBlock; preview: boolean }>()
const emit = defineEmits<{ edit: []; remove: [] }>()
const builder = useBuilderStore()
</script>

<template>
  <!-- A hidden block stays in the builder, dimmed; the preview leaves it out, as
       readers get the page (BLD-10) -->
  <div v-if="child.visible !== false || !preview" class="group/nested relative">
    <!-- A button leads nowhere while the page is edited -->
    <div
      :class="child.visible === false && 'opacity-50'"
      :inert="!preview && child.type === 'button'"
    >
      <ViewerBlock :block="child" :tutorial-id="builder.tutorialId ?? ''" />
    </div>
    <p
      v-if="child.visible === false"
      class="mt-1 flex items-center gap-1 font-sans text-[12px] text-b-muted"
    >
      <AppIcon icon="visibility_off" size="14" />Hidden from readers
    </p>
    <template v-if="!preview">
      <div
        class="pointer-events-none absolute -inset-1 rounded-brand border-2 border-brand opacity-0 group-focus-within/nested:opacity-100 group-hover/nested:opacity-100"
      />
      <div
        class="absolute right-0 top-0 z-10 flex rounded-chip bg-brand font-sans text-brand-on opacity-0 focus-within:opacity-100 group-hover/nested:opacity-100"
      >
        <button
          type="button"
          class="grid size-7 cursor-pointer place-items-center rounded-chip hover:bg-brand-on/15 focus-visible:!outline-offset-[-3px] focus-visible:!outline-brand-on"
          title="Edit nested block"
          @click.stop="emit('edit')"
        >
          <AppIcon icon="edit" size="16" />
        </button>
        <button
          type="button"
          class="grid size-7 cursor-pointer place-items-center rounded-chip hover:bg-brand-on/15 focus-visible:!outline-offset-[-3px] focus-visible:!outline-brand-on"
          title="Duplicate nested block"
          @click.stop="builder.duplicateBlock(child.id)"
        >
          <AppIcon icon="content_copy" size="16" />
        </button>
        <button
          type="button"
          class="grid size-7 cursor-pointer place-items-center rounded-chip hover:bg-brand-on/15 focus-visible:!outline-offset-[-3px] focus-visible:!outline-brand-on"
          title="Remove nested block"
          @click.stop="emit('remove')"
        >
          <AppIcon icon="close" size="16" />
        </button>
      </div>
    </template>
  </div>
</template>
