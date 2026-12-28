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
const codeBg = ref('')

let latest = 0
async function renderCode() {
  const mine = ++latest
  const theme = (p.value.theme as BundledTheme) || DEFAULT_THEME
  const lang = ((p.value.language as string) || 'text').toLowerCase()
  const lines = highlightLines(p.value.highlight_lines ?? p.value.highlightLines, p.value.code)
  const coloured = await highlightCode((p.value.code as string) || '', lang, theme, lines)
  if (mine !== latest) return // changed meanwhile
  codeHtml.value = coloured
  const match = codeHtml.value.match(/background-color:(#[0-9a-fA-F]{3,8}|[a-z]+)/)
  const themeIsDark = SHIKI_THEMES.find(t => t.value === theme)?.dark !== false
  codeBg.value = match ? match[1] : themeIsDark ? '#1e1e1e' : '#ffffff'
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
      class="flex items-center justify-between px-3 py-1.5 shrink-0 rounded-t-none"
      :style="{
        backgroundColor:
          codeBg ||
          (SHIKI_THEMES.find(t => t.value === (p.theme || DEFAULT_THEME))?.dark !== false
            ? '#1e1e1e'
            : '#ffffff'),
        borderBottom:
          SHIKI_THEMES.find(t => t.value === (p.theme || DEFAULT_THEME))?.dark !== false
            ? '1px solid #374151'
            : '1px solid #e5e7eb',
      }"
    >
      <!-- Theme selector -->
      <select
        :value="(p.theme as string) || DEFAULT_THEME"
        class="text-[10px] px-1 py-0.5 rounded border border-gray-600 bg-gray-800 text-gray-300 cursor-pointer outline-none"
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
      <div class="flex items-center gap-1">
        <button
          class="text-[10px] px-1.5 py-0.5 rounded transition-colors"
          :class="
            codeEditMode === 'edit'
              ? 'bg-blue-600 text-white'
              : 'bg-gray-700 text-gray-400 hover:text-white'
          "
          @click.stop="codeEditMode = 'edit'"
        >
          Edit
        </button>
        <button
          class="text-[10px] px-1.5 py-0.5 rounded transition-colors"
          :class="
            codeEditMode === 'preview'
              ? 'bg-blue-600 text-white'
              : 'bg-gray-700 text-gray-400 hover:text-white'
          "
          @click.stop="codeEditMode = 'preview'"
        >
          Preview
        </button>
      </div>
    </div>

    <!-- Inline textarea (edit tab) -->
    <textarea
      v-if="!preview && codeEditMode === 'edit'"
      :value="(p.code as string) || ''"
      placeholder="Paste or type your code here…"
      class="w-full min-h-[180px] text-gray-200 text-xs font-mono px-4 py-3 resize-y outline-none leading-relaxed border-none placeholder-gray-600"
      :style="{ backgroundColor: codeBg || '#1e1e1e' }"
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
    />
  </div>
</template>
