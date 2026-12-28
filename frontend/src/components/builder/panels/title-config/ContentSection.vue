<script setup lang="ts">
// The words of a title, and how they are written.
import type { SemanticTag, TextComponentConfig, TextTransform } from '@/types/blocks/textConfig'
import ChoiceBar from '../parts/ChoiceBar.vue'

type Content = NonNullable<TextComponentConfig['content']>
defineProps<{
  label: string
  text: string
  content: Content
  /** What it is on the page when nothing is chosen; left out where the block's
   * heading level decides that. */
  defaultTag?: SemanticTag
}>()
const emit = defineEmits<{ text: [text: string]; patch: [update: Partial<Content>] }>()

const TEXT_TRANSFORM_OPTIONS: { value: TextTransform; label: string }[] = [
  { value: 'none', label: 'Aa' },
  { value: 'uppercase', label: 'AA' },
  { value: 'lowercase', label: 'aa' },
  { value: 'capitalize', label: 'Aa Cap' },
]
const WIDTHS = ['auto', '600px', '800px', '100%'].map(w => ({ value: w, label: w }))

// Must cover every SemanticTag (types/blocks/textConfig.ts), or saved h5/h6 titles show a blank select.
const SEMANTIC_TAGS: { value: SemanticTag; title: string }[] = [
  ...([1, 2, 3, 4, 5, 6] as const).map(n => ({
    value: `h${n}` as const,
    title: `Heading, level ${n}`,
  })),
  { value: 'p', title: 'Paragraph' },
  { value: 'span', title: 'Plain text' },
]
</script>

<template>
  <div class="space-y-4">
    <VTextarea
      :model-value="text"
      :label="`${label} text`"
      :rows="3"
      auto-grow
      @update:model-value="emit('text', $event)"
    />
    <VSelect
      v-if="defaultTag"
      :model-value="content.semanticTag ?? defaultTag"
      :items="SEMANTIC_TAGS"
      label="Screen readers and search get it as"
      @update:model-value="emit('patch', { semanticTag: $event as SemanticTag })"
    />
    <div>
      <div class="insp-label">Text transform</div>
      <ChoiceBar
        :model-value="content.textTransform ?? 'none'"
        label="Text transform"
        :options="TEXT_TRANSFORM_OPTIONS"
        @update:model-value="emit('patch', { textTransform: $event })"
      />
    </div>
    <div>
      <div class="insp-label">Max width</div>
      <VTextField
        :model-value="content.maxWidth ?? ''"
        aria-label="Max width"
        placeholder="auto"
        @update:model-value="emit('patch', { maxWidth: $event || undefined })"
      />
      <ChoiceBar
        class="mt-2"
        :model-value="content.maxWidth ?? 'auto'"
        label="Common widths"
        :options="WIDTHS"
        optional
        @update:model-value="emit('patch', { maxWidth: $event === 'auto' ? undefined : $event })"
      />
    </div>
  </div>
</template>
