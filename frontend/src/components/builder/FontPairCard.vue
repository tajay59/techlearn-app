<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  selectedFont: string
  pairedFont: string
  score: number
  flipped: boolean
}>()

const emit = defineEmits<{
  (e: 'apply', heading: string, body: string): void
  (e: 'flip'): void
}>()

const headingFont = computed(() => (props.flipped ? props.pairedFont : props.selectedFont))
const bodyFont = computed(() => (props.flipped ? props.selectedFont : props.pairedFont))

const headingName = computed(() => headingFont.value.split(',')[0].replace(/'/g, '').trim())
const bodyName = computed(() => bodyFont.value.split(',')[0].replace(/'/g, '').trim())
</script>

<template>
  <div class="panel flex flex-col">
    <div class="flex items-center gap-2 border-b border-b-border py-1.5 pl-4 pr-1.5">
      <p class="mr-auto text-[12.5px] text-b-muted">
        <span class="font-mono text-[13px] font-medium text-b-ink">{{ score }}</span> pairing score
      </p>
      <button
        type="button"
        class="btn btn-sm btn-quiet"
        title="Swap heading / body"
        @click.stop="emit('flip')"
      >
        <AppIcon icon="swap_horiz" size="16" />Swap
      </button>
    </div>

    <div class="flex-1 px-4 pt-3">
      <p class="flex items-baseline gap-2 text-[12px] text-b-muted">
        Heading <span class="font-mono text-b-ink2">{{ headingName }}</span>
      </p>
      <p
        class="mt-1 text-[22px] font-bold leading-tight text-b-ink"
        :style="{ fontFamily: headingFont }"
      >
        The quick brown fox
      </p>
      <p class="mt-4 flex items-baseline gap-2 text-[12px] text-b-muted">
        Body <span class="font-mono text-b-ink2">{{ bodyName }}</span>
      </p>
      <p class="mt-1 text-[14px] leading-6 text-b-ink2" :style="{ fontFamily: bodyFont }">
        Jumped over the lazy dog. The five boxing wizards jump quickly.
      </p>
    </div>

    <div class="p-4">
      <button
        type="button"
        class="btn btn-sm w-full"
        @click.stop="emit('apply', headingFont, bodyFont)"
      >
        Apply to tutorial
      </button>
    </div>
  </div>
</template>
