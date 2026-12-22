<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { CodeAnnotation } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import { SHIKI_LANGS, SHIKI_THEMES } from '@/composables/useShiki'
import PanelContainerStyle from './PanelContainerStyle.vue'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)

function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

// ── Annotations ───────────────────────────────────────────────────────────────

const ANNOTATION_COLORS = [
  '#3b82f6',
  '#10b981',
  '#f59e0b',
  '#ef4444',
  '#8b5cf6',
  '#ec4899',
  '#06b6d4',
  '#84cc16',
]

function annotations(): CodeAnnotation[] {
  return (p.value.annotations as CodeAnnotation[]) ?? []
}

function setAnnotations(anns: CodeAnnotation[]) {
  update(
    'annotations',
    [...anns].sort((a, b) => a.line_start - b.line_start),
  )
}

function addAnnotation() {
  const ann: CodeAnnotation = {
    id: crypto.randomUUID(),
    line_start: 1,
    label: 'Annotation',
    color: ANNOTATION_COLORS[annotations().length % ANNOTATION_COLORS.length],
  }
  setAnnotations([...annotations(), ann])
  expandedAnns.value = [ann.id]
}

function removeAnnotation(id: string) {
  setAnnotations(annotations().filter(a => a.id !== id))
}

function updateAnnotation(id: string, field: keyof CodeAnnotation, val: unknown) {
  setAnnotations(annotations().map(a => (a.id === id ? { ...a, [field]: val } : a)))
}

const expandedAnns = ref<string[]>([])

const LANGUAGE_OPTIONS = ['plaintext', ...[...SHIKI_LANGS].sort()]
const DARK_THEMES = SHIKI_THEMES.filter(t => t.dark)
const LIGHT_THEMES = SHIKI_THEMES.filter(t => !t.dark)

const LINE_HEIGHT_OPTIONS = [
  { label: '1.4 — Tight', value: 1.4 },
  { label: '1.5', value: 1.5 },
  { label: '1.65 — Default', value: 1.65 },
  { label: '1.75', value: 1.75 },
  { label: '2.0 — Spacious', value: 2.0 },
]
</script>

<template>
  <VSheet class="flex flex-col h-full" color="transparent">
    <VTabs v-model="tab" density="compact" class="shrink-0 border-b border-gray-100">
      <VTab value="component">Component</VTab>
      <VTab value="container">Container</VTab>
    </VTabs>

    <VTabsWindow v-model="tab" class="flex-1 overflow-y-auto">
      <!-- ══════════════════════════════════════════════
            COMPONENT TAB
      ══════════════════════════════════════════════ -->
      <VTabsWindowItem value="component">
        <VExpansionPanels multiple :model-value="[0, 1, 2, 3]">
          <!-- ── Code ────────────────────────────────────────────────────── -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>Code</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Language</div>
                  <VAutocomplete
                    :model-value="(p.language as string) || 'plaintext'"
                    :items="LANGUAGE_OPTIONS"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('language', v)"
                  />
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Theme</div>
                  <VSelect
                    :model-value="(p.theme as string) || 'dark-plus'"
                    :items="[
                      { props: { disabled: true }, title: '── Dark ──', value: '__dark_header' },
                      ...DARK_THEMES.map(t => ({ title: t.label, value: t.value })),
                      { props: { disabled: true }, title: '── Light ──', value: '__light_header' },
                      ...LIGHT_THEMES.map(t => ({ title: t.label, value: t.value })),
                    ]"
                    item-title="title"
                    item-value="value"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('theme', v)"
                  />
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1">
                    Filename <span class="text-gray-400">(optional)</span>
                  </div>
                  <VTextField
                    :model-value="(p.filename as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    placeholder="e.g. main.cpp"
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('filename', v)"
                  />
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Code</div>
                  <VTextarea
                    :model-value="(p.code as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    rows="10"
                    placeholder="Paste your code here…"
                    class="border rounded-xl border-neutral-300 overflow-hidden font-mono text-xs"
                    style="
                      font-family: 'Fira Code', 'JetBrains Mono', ui-monospace, monospace;
                      font-size: 12px;
                    "
                    @update:model-value="v => update('code', v)"
                  />
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Display ──────────────────────────────────────────────────── -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>Display</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Annotation layout</div>
                  <VBtnToggle
                    :model-value="(p.annotation_style as string) ?? 'sidebar'"
                    mandatory
                    density="compact"
                    variant="outlined"
                    divided
                    rounded="lg"
                    class="w-full"
                    @update:model-value="v => update('annotation_style', v)"
                  >
                    <VBtn value="sidebar" class="flex-1 text-xs">Sidebar</VBtn>
                    <VBtn value="inline" class="flex-1 text-xs">Inline</VBtn>
                  </VBtnToggle>
                </div>

                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Line height</div>
                  <VSelect
                    :model-value="(p.line_height as number) ?? 1.65"
                    :items="LINE_HEIGHT_OPTIONS"
                    item-title="label"
                    item-value="value"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    @update:model-value="v => update('line_height', v)"
                  />
                </div>

                <div class="flex items-center justify-between py-0.5">
                  <span class="text-[13px] text-gray-700">Show line numbers</span>
                  <VSwitch
                    :model-value="p.line_numbers !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('line_numbers', v)"
                    inset
                  />
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Annotations ──────────────────────────────────────────────── -->
          <VExpansionPanel :value="2">
            <VExpansionPanelTitle>
              <div class="flex items-center justify-between w-full pr-2">
                <span>
                  Annotations
                  <VChip size="x-small" class="ml-1.5" color="primary" variant="tonal">{{
                    annotations().length
                  }}</VChip>
                </span>
                <VBtn size="x-small" variant="tonal" color="primary" @click.stop="addAnnotation">
                  <AppIcon icon="add" class="text-[13px] mr-0.5" />Add
                </VBtn>
              </div>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="pb-2">
                <div
                  v-if="annotations().length === 0"
                  class="text-[11px] text-gray-400 text-center py-4 border border-dashed border-gray-200 rounded-xl"
                >
                  No annotations yet — click Add to start.
                </div>

                <VExpansionPanels v-else v-model="expandedAnns" multiple variant="accordion">
                  <VExpansionPanel
                    v-for="ann in annotations()"
                    :key="ann.id"
                    :value="ann.id"
                    elevation="0"
                    class="border border-gray-200 rounded-xl mb-1.5 overflow-hidden"
                  >
                    <VExpansionPanelTitle class="py-2 px-3 min-h-0">
                      <div class="flex items-center gap-2 flex-1 min-w-0">
                        <span
                          class="w-3 h-3 rounded-full shrink-0 ring-1 ring-white shadow-sm"
                          :style="{ backgroundColor: ann.color }"
                        />
                        <span class="text-[10px] font-mono text-gray-400 shrink-0">
                          L{{ ann.line_start
                          }}{{
                            ann.line_end && ann.line_end !== ann.line_start
                              ? `–${ann.line_end}`
                              : ''
                          }}
                        </span>
                        <span class="text-[12px] text-gray-700 truncate">{{
                          ann.label || 'Untitled'
                        }}</span>
                      </div>
                    </VExpansionPanelTitle>

                    <VExpansionPanelText>
                      <div class="space-y-2.5 pb-1">
                        <!-- Line range -->
                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="text-[10px] text-gray-400 mb-0.5">Start line</div>
                            <VTextField
                              :model-value="ann.line_start"
                              type="number"
                              min="1"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              @update:model-value="
                                v => updateAnnotation(ann.id, 'line_start', Math.max(1, Number(v)))
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[10px] text-gray-400 mb-0.5">
                              End line <span class="text-gray-300">(opt)</span>
                            </div>
                            <VTextField
                              :model-value="ann.line_end ?? ''"
                              type="number"
                              min="1"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="same"
                              @update:model-value="
                                v =>
                                  updateAnnotation(
                                    ann.id,
                                    'line_end',
                                    v ? Math.max(Number(v), ann.line_start) : undefined,
                                  )
                              "
                            />
                          </div>
                        </div>

                        <!-- Label -->
                        <div>
                          <div class="text-[10px] text-gray-400 mb-0.5">Label</div>
                          <VTextField
                            :model-value="ann.label"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            placeholder="Short title"
                            class="border rounded-xl border-neutral-300 overflow-hidden"
                            @update:model-value="v => updateAnnotation(ann.id, 'label', v)"
                          />
                        </div>

                        <!-- Description -->
                        <div>
                          <div class="text-[10px] text-gray-400 mb-0.5">
                            Description <span class="text-gray-300">(shown on hover)</span>
                          </div>
                          <VTextarea
                            :model-value="ann.description ?? ''"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            rows="2"
                            auto-grow
                            placeholder="Longer explanation…"
                            class="border rounded-xl border-neutral-300 overflow-hidden"
                            @update:model-value="
                              v => updateAnnotation(ann.id, 'description', v || undefined)
                            "
                          />
                        </div>

                        <!-- Color -->
                        <div>
                          <div class="text-[10px] text-gray-400 mb-1">Color</div>
                          <div class="flex items-center gap-2">
                            <div class="flex gap-1.5 flex-wrap">
                              <button
                                v-for="color in ANNOTATION_COLORS"
                                :key="color"
                                class="w-6 h-6 rounded-full ring-2 transition-all"
                                :class="
                                  ann.color === color
                                    ? 'ring-gray-700 scale-110'
                                    : 'ring-transparent hover:ring-gray-300'
                                "
                                :style="{ backgroundColor: color }"
                                @click="updateAnnotation(ann.id, 'color', color)"
                              />
                            </div>
                            <input
                              type="color"
                              :value="ann.color"
                              class="w-6 h-6 rounded cursor-pointer border border-gray-200 p-0.5 shrink-0"
                              @input="
                                updateAnnotation(
                                  ann.id,
                                  'color',
                                  ($event.target as HTMLInputElement).value,
                                )
                              "
                            />
                          </div>
                        </div>

                        <!-- Remove -->
                        <div class="flex justify-end pt-1">
                          <VBtn
                            size="x-small"
                            variant="text"
                            color="error"
                            @click="removeAnnotation(ann.id)"
                          >
                            <AppIcon icon="delete" class="text-[14px] mr-0.5" />
                            Remove
                          </VBtn>
                        </div>
                      </div>
                    </VExpansionPanelText>
                  </VExpansionPanel>
                </VExpansionPanels>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>
        </VExpansionPanels>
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
