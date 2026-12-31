<script setup lang="ts">
import { highlightLines } from '@/utils/highlightLines'
import { ref, computed, watch, onMounted } from 'vue'
import { useBuilderStore } from '@/stores/builder'
import type { AnyBlock } from '@/types/tutorial'
import { highlightCode, SHIKI_THEMES, DEFAULT_THEME } from '@/composables/useShiki'
import type { BundledTheme } from 'shiki'
import ViewerCodeBlock from '@/components/viewer/blocks/ViewerCodeBlock.vue'

const props = defineProps<{ block: AnyBlock; preview: boolean }>()

const builder = useBuilderStore()
// The store replaces a block's settings on each change, so read them each time.
const p = computed(() => props.block.props as Record<string, any>)

const codeEditMode = ref<'edit' | 'preview'>('edit')
const codeHtml = ref('')
// The colours of the chosen code theme, for the box the code is typed in
const codeBg = ref('var(--b-card)')
const codeInk = ref('var(--b-ink)')

let latest = 0
async function renderCode() {
  const mine = ++latest
  const theme = (p.value.theme as BundledTheme) || DEFAULT_THEME
  const lang = ((p.value.language as string) || 'text').toLowerCase()
  const lines = highlightLines(p.value.highlight_lines ?? p.value.highlightLines, p.value.code)
  const coloured = await highlightCode((p.value.code as string) || '', lang, theme, lines)
  if (mine !== latest) return // changed meanwhile
  codeHtml.value = coloured
  const colours = codeHtml.value.match(/background-color:([^;"]+);\s*color:([^;"]+)/)
  if (colours) [, codeBg.value, codeInk.value] = colours
}

onMounted(renderCode)
watch(
  () => [
    p.value.code,
    p.value.language,
    p.value.theme,
    p.value.highlight_lines,
    p.value.highlightLines,
  ],
  renderCode,
)

function onCodeInput(e: Event) {
  builder.updateProp(props.block.id, 'code', (e.target as HTMLTextAreaElement).value)
}
</script>

<template>
  <div class="w-full flex flex-col" @click.stop>
    <!-- Edit/Preview tab bar (builder edit mode only) -->
    <div
      v-if="!preview"
      class="flex shrink-0 items-center justify-between gap-2 border-b border-b-border bg-b-surface px-3 py-1.5 font-sans"
    >
      <!-- Theme selector -->
      <select
        :value="(p.theme as string) || DEFAULT_THEME"
        aria-label="Code colours"
        class="field field-sm !w-auto"
        @change.stop="
          builder.updateProp(block.id, 'theme', ($event.target as HTMLSelectElement).value)
        "
        @click.stop
      >
        <optgroup label="── Dark ──">
          <option v-for="t in SHIKI_THEMES.filter(t => t.dark)" :key="t.value" :value="t.value">
            {{ t.label }}
          </option>
        </optgroup>
        <optgroup label="── Light ──">
          <option v-for="t in SHIKI_THEMES.filter(t => !t.dark)" :key="t.value" :value="t.value">
            {{ t.label }}
          </option>
        </optgroup>
      </select>
      <!-- Edit / Preview tabs -->
      <div class="flex rounded-brand bg-b-surface2 p-0.5" role="group" aria-label="Code view">
        <button
          v-for="mode in ['edit', 'preview'] as const"
          :key="mode"
          type="button"
          class="h-7 cursor-pointer rounded-chip border border-transparent px-2.5 text-[12.5px] font-medium text-b-ink2 aria-pressed:border-b-border aria-pressed:bg-b-card aria-pressed:text-b-ink"
          :aria-pressed="codeEditMode === mode"
          @click.stop="codeEditMode = mode"
        >
          {{ mode === 'edit' ? 'Edit' : 'Preview' }}
        </button>
      </div>
    </div>

    <!-- Inline textarea (edit tab) -->
    <textarea
      v-if="!preview && codeEditMode === 'edit'"
      :value="(p.code as string) || ''"
      placeholder="Paste or type your code here…"
      aria-label="Code"
      class="min-h-[180px] w-full resize-y border-none px-4 py-3 font-mono text-[13px] leading-relaxed outline-offset-[-3px] placeholder:text-current placeholder:opacity-70"
      :style="{ backgroundColor: codeBg, color: codeInk }"
      spellcheck="false"
      autocomplete="off"
      autocorrect="off"
      @input="onCodeInput"
      @click.stop
    />

    <!-- ViewerCodeBlock for preview tab and published mode -->
    <ViewerCodeBlock
      v-else
      :code="(p.code as string) || ''"
      :language="(p.language as string) || undefined"
      :filename="(p.filename as string) || undefined"
      :line-numbers="(p.line_numbers ?? p.lineNumbers) !== false"
      :copy-button="(p.copy_button ?? p.showCopy) !== false"
      :theme="(p.theme as string) || DEFAULT_THEME"
      :highlight-lines="highlightLines(p.highlight_lines ?? p.highlightLines, p.code)"
      :line-height="(p.line_height ?? p.lineHeight) || undefined"
      :wrap="!!p.wrap"
    />
  </div>
</template>
