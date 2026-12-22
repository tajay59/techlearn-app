<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import TitleConfigPanel from './TitleConfigPanel.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'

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
  { value: 'left', icon: 'format_align_left' },
  { value: 'center', icon: 'format_align_center' },
  { value: 'right', icon: 'format_align_right' },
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
        <div class="px-4 pt-3 pb-2 flex items-center gap-0.5 flex-wrap border-b border-gray-100">
          <VBtn
            v-for="btn in TOOLBAR"
            :key="btn.title"
            :title="btn.title"
            icon
            variant="text"
            size="x-small"
            class="text-gray-500"
            @click="btn.action()"
          >
            <AppIcon :icon="btn.icon" class="text-[16px]!" />
          </VBtn>
        </div>

        <!-- Markdown textarea -->
        <div class="px-4 pt-3">
          <VTextarea
            ref="ta"
            :model-value="p.text ?? ''"
            rows="8"
            density="compact"
            variant="solo-inverted"
            flat
            hide-details
            auto-grow
            placeholder="Write your content here…"
            class="font-mono text-xs border rounded-xl border-neutral-300 overflow-hidden"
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
          <div class="text-[11px] text-gray-500 mb-1.5">Alignment</div>
          <VBtnToggle
            :model-value="p.alignment ?? 'left'"
            mandatory
            density="compact"
            variant="outlined"
            divided
            rounded="lg"
            class="w-full"
            @update:model-value="v => update('alignment', v)"
          >
            <VBtn v-for="a in ALIGNMENT_OPTIONS" :key="a.value" :value="a.value" class="flex-1">
              <AppIcon :icon="a.icon" class="text-[16px]!" />
            </VBtn>
          </VBtnToggle>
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
