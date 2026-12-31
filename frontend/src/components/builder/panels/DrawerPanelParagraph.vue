<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import TitleConfigPanel from './TitleConfigPanel.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'
import ChoiceBar from './parts/ChoiceBar.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)

function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

// ── Markdown toolbar ───────────────────────────────────────────────────────
const ta = ref<HTMLTextAreaElement | null>(null)

function wrapSelection(before: string, after: string = before) {
  const el = ta.value
  if (!el) return
  const s = el.selectionStart,
    e = el.selectionEnd
  const sel = el.value.slice(s, e)
  const wrapped = sel ? `${before}${sel}${after}` : `${before}text${after}`
  update('text', el.value.slice(0, s) + wrapped + el.value.slice(e))
  setTimeout(() => {
    el.focus()
    el.setSelectionRange(s + before.length, s + before.length + (sel || 'text').length)
  }, 0)
}

function insertLink() {
  const el = ta.value
  if (!el) return
  const s = el.selectionStart,
    e = el.selectionEnd
  const sel = el.value.slice(s, e) || 'link text'
  const snippet = `[${sel}](https://)`
  update('text', el.value.slice(0, s) + snippet + el.value.slice(e))
  setTimeout(() => {
    el.focus()
    el.setSelectionRange(s + sel.length + 3, s + snippet.length - 1)
  }, 0)
}

const TOOLBAR = [
  { title: 'Bold', icon: 'format_bold', action: () => wrapSelection('**') },
  { title: 'Italic', icon: 'format_italic', action: () => wrapSelection('_') },
  { title: 'Inline code', icon: 'code', action: () => wrapSelection('`') },
  { title: 'Link', icon: 'link', action: insertLink },
  { title: 'Bullet list', icon: 'format_list_bulleted', action: () => wrapSelection('- ', '') },
  { title: 'Numbered list', icon: 'format_list_numbered', action: () => wrapSelection('1. ', '') },
  { title: 'Blockquote', icon: 'format_quote', action: () => wrapSelection('> ', '') },
  { title: 'Heading', icon: 'title', action: () => wrapSelection('## ', '') },
]

const ALIGNMENT_OPTIONS = [
  { value: 'left', label: 'Left', icon: 'format_align_left' },
  { value: 'center', label: 'Centre', icon: 'format_align_center' },
  { value: 'right', label: 'Right', icon: 'format_align_right' },
]
</script>

<template>
  <VSheet class="flex-1 overflow-y-auto flex flex-col">
    <VTabs v-model="tab" color="primary" density="compact">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>
    <VDivider />

    <VTabsWindow v-model="tab" class="flex-1">
      <!-- ══════════════════════════════════════════════
            COMPONENT TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="component" class="flex flex-col">
        <!-- Markdown toolbar -->
        <div class="px-4 pt-3 pb-2 flex items-center gap-0.5 flex-wrap border-b border-b-border">
          <button
            type="button"
            class="insp-icon"
            :aria-label="btn.title"
            v-for="btn in TOOLBAR"
            :key="btn.title"
            :title="btn.title"
            @click="btn.action()"
          >
            <AppIcon :icon="btn.icon" size="18" />
          </button>
        </div>

        <!-- Markdown textarea -->
        <div class="px-4 pt-3">
          <VTextarea
            ref="ta"
            :model-value="p.text ?? ''"
            rows="8"
            density="compact"
            hide-details
            auto-grow
            placeholder="Write your content here…"
            class="font-mono text-xs"
            @update:model-value="update('text', $event)"
            @vue:mounted="
              (vnode: any) => {
                ta = vnode.el?.querySelector('textarea') ?? null
              }
            "
          />
        </div>

        <!-- Alignment -->
        <div class="px-4 pt-3 pb-2">
          <div class="insp-label">Alignment</div>
          <ChoiceBar
            label="Alignment"
            :model-value="p.alignment ?? 'left'"
            :options="ALIGNMENT_OPTIONS"
            icons-only
            @update:model-value="v => update('alignment', v)"
          />
        </div>

        <VDivider />

        <!-- TitleConfigPanel — typography/layout/appearance only (no content section) -->
        <TitleConfigPanel
          :blockId="block.id"
          configKey="textConfig"
          label="Paragraph"
          :modelValue="p.textConfig"
          hide-content
          @update:modelValue="v => update('textConfig', v)"
        />
      </VTabsWindowItem>

      <!-- ══════════════════════════════════════════════
            CONTAINER TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="container">
        <PanelContainerStyle :block="block" />
      </VTabsWindowItem>
    </VTabsWindow>
  </VSheet>
</template>
