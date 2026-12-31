<script setup lang="ts">
// The captions of an uploaded video: a .vtt or .srt file, kept in the block.
import { computed, ref } from 'vue'
import { CAPTIONS_MAX_BYTES, CAPTION_LANGUAGES, countCaptions, toWebVtt } from '@/utils/captions'

const props = defineProps<{ captions?: string; language?: string }>()
const emit = defineEmits<{ captions: [vtt: string]; language: [code: string] }>()

const input = ref<HTMLInputElement | null>(null)
const problem = ref('')
const count = computed(() => countCaptions(props.captions))

async function read(event: Event) {
  const field = event.target as HTMLInputElement
  const file = field.files?.[0]
  field.value = '' // so that the same file can be chosen again once it is corrected
  if (!file) return
  problem.value = ''
  if (file.size > CAPTIONS_MAX_BYTES) {
    problem.value = 'This file is too large for captions: at most 200 KB.'
    return
  }
  const vtt = toWebVtt(await file.text())
  if (vtt) emit('captions', vtt)
  else problem.value = 'There are no captions in this file. Choose a .vtt or .srt file.'
}
</script>

<template>
  <div class="space-y-1.5 pt-1" role="group" aria-label="Captions">
    <div class="insp-label">Captions</div>
    <div
      v-if="count"
      class="flex items-center gap-2 rounded-brand border border-b-border px-3 py-1.5 text-[13px]"
    >
      <AppIcon icon="closed_caption" size="18" class="text-b-muted" />
      <span class="mr-auto">{{ count }} caption{{ count === 1 ? '' : 's' }}</span>
      <button
        type="button"
        class="insp-icon insp-remove"
        title="Remove captions"
        aria-label="Remove captions"
        @click="$emit('captions', '')"
      >
        <AppIcon icon="close" size="16" />
      </button>
    </div>
    <VSelect
      v-if="count"
      :model-value="language ?? 'en'"
      :items="CAPTION_LANGUAGES"
      item-title="label"
      aria-label="Language of the captions"
      @update:model-value="v => $emit('language', v)"
    />
    <input
      ref="input"
      type="file"
      accept=".vtt,.srt,text/vtt"
      class="hidden"
      aria-hidden="true"
      tabindex="-1"
      @change="read"
    />
    <button type="button" class="btn btn-sm w-full" @click="input?.click()">
      <AppIcon icon="upload" size="16" />{{
        count ? 'Change captions…' : 'Add a .vtt or .srt file…'
      }}
    </button>
    <p v-if="problem" class="text-[12px] text-st-danger" role="alert">{{ problem }}</p>
    <p v-else-if="!count" class="insp-hint">
      People who can't hear the video, or have the sound off, need them for anything that is said.
    </p>
  </div>
</template>
