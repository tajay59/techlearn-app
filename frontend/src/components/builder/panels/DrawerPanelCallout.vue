<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'
import ChoiceBar from './parts/ChoiceBar.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)

function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

const VARIANTS = [
  { value: 'note', label: 'Note', dot: 'var(--st-info)' },
  { value: 'warning', label: 'Warning', dot: 'var(--st-warning)' },
  { value: 'tip', label: 'Tip', dot: 'var(--st-success)' },
  { value: 'important', label: 'Important', dot: 'var(--st-danger)' },
]

// '' = outlined all round, the default (viewer ViewerCallout.vue).
const accentSide = computed(
  () => (p.value.accentSide as string | undefined) ?? (p.value.accentWidth ? 'left' : ''),
)
const ACCENT_SIDES = [
  { value: '', label: 'All' },
  { value: 'left', label: 'Left' },
  { value: 'right', label: 'Right' },
  { value: 'top', label: 'Top' },
  { value: 'bottom', label: 'Bottom' },
]

// ── Markdown toolbar ───────────────────────────────────────────────────────
const ta = ref<HTMLTextAreaElement | null>(null)

function wrapSelection(before: string, after: string = before) {
  const el = ta.value
  if (!el) return
  const s = el.selectionStart,
    e = el.selectionEnd
  const sel = el.value.slice(s, e)
  const wrapped = sel ? `${before}${sel}${after}` : `${before}text${after}`
  update('body', el.value.slice(0, s) + wrapped + el.value.slice(e))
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
  update('body', el.value.slice(0, s) + snippet + el.value.slice(e))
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
        <!-- Variant -->
        <div class="px-4 pt-3 pb-2">
          <div class="insp-label">Variant</div>
          <ChoiceBar
            label="Variant"
            :columns="2"
            :model-value="p.variant ?? 'note'"
            :options="VARIANTS"
            @update:model-value="v => update('variant', v)"
          />
        </div>

        <VDivider />

        <!-- Accent -->
        <div class="px-4 pt-3 pb-2 space-y-2">
          <div class="insp-group">Accent</div>
          <div>
            <div class="insp-label">Side</div>
            <ChoiceBar
              label="Side"
              :model-value="accentSide"
              :options="ACCENT_SIDES"
              @update:model-value="v => update('accentSide', v)"
            />
          </div>
          <div v-if="accentSide">
            <div class="insp-label">Width</div>
            <VTextField
              aria-label="Width"
              :model-value="(p.accentWidth as string) ?? ''"
              density="compact"
              hide-details
              placeholder="4px"
              @update:model-value="v => update('accentWidth', v)"
            />
          </div>
        </div>

        <VDivider />

        <!-- Header override -->
        <div class="px-4 pt-3 pb-2">
          <div class="insp-label">
            Header label <span class="text-b-muted">(optional override)</span>
          </div>
          <VTextField
            aria-label="Header label"
            :model-value="(p.header as string) ?? ''"
            density="compact"
            hide-details
            :placeholder="((p.variant ?? 'note') as string).toUpperCase()"
            @update:model-value="v => update('header', v)"
          />
        </div>

        <VDivider />

        <!-- Markdown toolbar -->
        <div class="px-4 pt-3 pb-2 flex items-center gap-0.5 flex-wrap border-b border-b-border">
          <div class="text-[12px] text-b-muted w-full mb-1">Body</div>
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

        <!-- Body textarea -->
        <div class="px-4 pt-2 pb-3">
          <VTextarea
            ref="ta"
            :model-value="(p.body as string) ?? ''"
            rows="6"
            density="compact"
            hide-details
            auto-grow
            placeholder="Callout body text…"
            class="font-mono text-xs"
            @update:model-value="v => update('body', v)"
            @vue:mounted="
              (vnode: any) => {
                ta = vnode.el?.querySelector('textarea') ?? null
              }
            "
          />
        </div>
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
