<script setup lang="ts">
// A dialog with a title, a body and its buttons. Escape and a click beside it
// close it, and the focus goes back to where it was.
import { useId } from 'vue'
import { useFocusReturn } from '@/composables/useFocusReturn'

withDefaults(defineProps<{ title: string; note?: string; width?: number | string }>(), {
  note: undefined,
  width: 480,
})
const open = defineModel<boolean>({ required: true })
useFocusReturn(open)
const id = useId()
</script>

<template>
  <VDialog v-model="open" :max-width="width" :aria-labelledby="id" scrollable>
    <VCard class="!text-b-ink">
      <div class="flex items-start gap-3 px-5 pb-3 pt-5">
        <div class="min-w-0 flex-1">
          <h2 :id="id" class="display text-[17px] font-semibold leading-6">{{ title }}</h2>
          <p v-if="note" class="mt-1 text-[13px] leading-5 text-b-muted">{{ note }}</p>
        </div>
        <slot name="corner" />
      </div>
      <div class="min-h-0 overflow-y-auto px-5 py-2"><slot /></div>
      <div class="flex flex-wrap justify-end gap-2 px-5 pb-5 pt-4"><slot name="actions" /></div>
    </VCard>
  </VDialog>
</template>
