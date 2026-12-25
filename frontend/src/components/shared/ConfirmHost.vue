<script setup lang="ts">
// Shows the question of useConfirm(). The app shell has the only one.
import { ref, watch } from 'vue'
import { openQuestion, type OpenQuestion } from '@/composables/useConfirm'
import { useFocusReturn } from '@/composables/useFocusReturn'

const open = ref(false)
useFocusReturn(open)
// Kept while the dialog fades out, after the question itself is gone
const question = ref<OpenQuestion | null>(null)

watch(
  openQuestion,
  now => {
    if (now) question.value = now
    open.value = !!now
  },
  { immediate: true },
)

/** The safe answer has the focus where the other one can't be undone. */
const cancel = ref<{ $el: HTMLElement } | null>(null)
const accept = ref<{ $el: HTMLElement } | null>(null)
function focusAnswer() {
  ;(question.value?.danger ? cancel : accept).value?.$el.focus()
}
</script>

<template>
  <!-- Escape and a click beside it mean no -->
  <VDialog
    :model-value="open"
    max-width="440"
    role="alertdialog"
    aria-labelledby="confirm-title"
    aria-describedby="confirm-message"
    @after-enter="focusAnswer"
    @update:model-value="yes => !yes && question?.answer(false)"
  >
    <VCard v-if="question" class="p-5">
      <div class="flex gap-3">
        <AppIcon v-if="question.danger" icon="warning" size="22" class="shrink-0 text-st-danger" />
        <div class="min-w-0">
          <h2 id="confirm-title" class="display text-[17px] font-semibold leading-6 text-b-ink">
            {{ question.title }}
          </h2>
          <p id="confirm-message" class="mt-1.5 text-[14px] leading-6 text-b-ink2 break-words">
            {{ question.message }}
          </p>
        </div>
      </div>
      <div class="mt-5 flex flex-wrap justify-end gap-2">
        <VBtn
          ref="cancel"
          variant="outlined"
          color="var(--b-ink)"
          class="!border-b-border2"
          @click="question.answer(false)"
          >{{ question.cancel ?? 'Cancel' }}</VBtn
        >
        <VBtn
          ref="accept"
          :color="question.danger ? 'error' : 'primary'"
          @click="question.answer(true)"
          >{{ question.accept }}</VBtn
        >
      </div>
    </VCard>
  </VDialog>
</template>
