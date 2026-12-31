<script setup lang="ts" generic="L extends string">
// The level of a heading: its size, and its place in the outline that screen
// readers and search engines read. Older blocks can hold another one for the
// outline (`semanticTag`), which wins there; choosing a level removes it.
import { computed } from 'vue'
import { useBuilderStore } from '@/stores/builder'
import type { TextComponentConfig } from '@/types/blocks/textConfig'
import type { AnyBlock } from '@/types/tutorial'
import ChoiceBar from './ChoiceBar.vue'

const props = defineProps<{ block: AnyBlock; levels: readonly L[] }>()
const builder = useBuilderStore()

const p = computed(
  () => props.block.props as { level?: L; textConfig?: TextComponentConfig } | undefined,
)
const level = computed(() => p.value?.level ?? ('h2' as L))
const options = computed(() => props.levels.map(l => ({ value: l, label: l.toUpperCase() })))
const other = computed(() => {
  const tag = p.value?.textConfig?.content?.semanticTag
  return tag && tag !== level.value ? tag : null
})
const NAMES: Record<string, string> = { p: 'a paragraph', span: 'plain text' }

function choose(value: L) {
  if (value !== level.value) builder.updateProp(props.block.id, 'level', value)
  const config = p.value?.textConfig
  if (!config?.content?.semanticTag) return
  const { semanticTag: _, ...content } = config.content
  builder.updateProp(props.block.id, 'textConfig', { ...config, content })
}
</script>

<template>
  <div class="px-4 pt-4 pb-3">
    <div class="insp-label">Heading level</div>
    <ChoiceBar
      label="Heading level"
      :model-value="level"
      :options="options"
      @update:model-value="v => v && choose(v)"
    />
    <p v-if="other" class="insp-hint">
      Screen readers and search engines get {{ NAMES[other] ?? other.toUpperCase() }} here.
      <button type="button" class="link" @click="choose(level)">
        Use {{ level.toUpperCase() }} for them too
      </button>
    </p>
  </div>
</template>
