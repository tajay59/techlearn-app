<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
import PanelContainerStyle from './PanelContainerStyle.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)

function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

const VARIANTS = [
  { value: 'note', label: 'Note', dot: '#60a5fa', pill: '#dbeafe', pillText: '#1e40af' },
  { value: 'warning', label: 'Warning', dot: '#f59e0b', pill: '#fef3c7', pillText: '#92400e' },
  { value: 'tip', label: 'Tip', dot: '#34d399', pill: '#d1fae5', pillText: '#065f46' },
  { value: 'important', label: 'Important', dot: '#f87171', pill: '#fee2e2', pillText: '#991b1b' },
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
          <div class="text-[11px] text-gray-500 mb-1.5">Variant</div>
          <VBtnToggle
            :model-value="p.variant ?? 'note'"
            mandatory
            density="compact"
            variant="outlined"
            rounded="lg"
            class="grid grid-cols-2 w-full"
            @update:model-value="v => update('variant', v)"
          >
            <VBtn v-for="v in VARIANTS" :key="v.value" :value="v.value" class="flex-1">
              <span
                class="w-1.5 h-1.5 rounded-full shrink-0 mr-1.5"
                :style="{ background: v.dot }"
              />
              <span
                class="text-[10px] font-bold tracking-widest uppercase px-1.5 py-0.5 rounded"
                :style="{ background: v.pill, color: v.pillText }"
                >{{ v.label }}</span
              >
            </VBtn>
          </VBtnToggle>
        </div>

        <VDivider />

        <!-- Title -->
        <div class="px-4 pt-3 pb-2 space-y-2">
          <div class="text-[11px] text-gray-500">Title</div>
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Badge text</div>
            <VTextField
              :model-value="(p.badge as string) ?? ''"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              :placeholder="((p.variant ?? 'note') as string).toUpperCase()"
              @update:model-value="v => update('badge', v)"
            />
          </div>
          <div>
            <div class="text-[10px] text-gray-400 mb-1">Subtitle</div>
            <VTextField
              :model-value="(p.subtitle as string) ?? ''"
              density="compact"
              variant="solo-inverted"
              flat
              hide-details
              class="border rounded-xl border-neutral-300 overflow-hidden"
              placeholder="e.g. Version 2.0+"
              @update:model-value="v => update('subtitle', v)"
            />
          </div>
        </div>

        <VDivider />

        <!-- Markdown toolbar -->
        <div class="px-4 pt-3 pb-1 flex items-center gap-0.5 flex-wrap border-b border-gray-100">
          <div class="text-[11px] text-gray-500 w-full mb-1">Body</div>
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

        <!-- Body textarea -->
        <div class="px-4 pt-2 pb-3">
          <VTextarea
            ref="ta"
            :model-value="(p.body as string) ?? ''"
            rows="6"
            density="compact"
            variant="solo-inverted"
            flat
            hide-details
            auto-grow
            placeholder="Note body text…"
            class="font-mono text-xs border rounded-xl border-neutral-300 overflow-hidden"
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
