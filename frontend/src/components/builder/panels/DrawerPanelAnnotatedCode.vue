<script setup lang="ts">
import { ref, computed } from 'vue'
import type { AnyBlock } from '@/types/tutorial'
import type { CodeAnnotation } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import { SHIKI_LANGS, SHIKI_THEMES } from '@/composables/useShiki'
import PanelContainerStyle from './PanelContainerStyle.vue'
import ChoiceBar from './parts/ChoiceBar.vue'
import SwitchRow from './parts/SwitchRow.vue'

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

const ANNOTATION_LAYOUT_OPTIONS = [
  { value: 'sidebar', label: 'Sidebar' },
  { value: 'inline', label: 'Inline' },
] as const
</script>

<template>
  <VSheet class="flex flex-col h-full" color="transparent">
    <VTabs v-model="tab" density="compact" class="shrink-0 border-b border-b-border">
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
              <div class="space-y-3">
                <div>
                  <div class="insp-label">Language</div>
                  <VAutocomplete
                    aria-label="Language"
                    :model-value="(p.language as string) || 'plaintext'"
                    :items="LANGUAGE_OPTIONS"
                    density="compact"
                    hide-details
                    @update:model-value="v => update('language', v)"
                  />
                </div>

                <div>
                  <div class="insp-label">Theme</div>
                  <VSelect
                    aria-label="Theme"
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
                    hide-details
                    @update:model-value="v => update('theme', v)"
                  />
                </div>

                <div>
                  <div class="insp-label">
                    Filename <span class="text-b-muted">(optional)</span>
                  </div>
                  <VTextField
                    aria-label="Filename"
                    :model-value="(p.filename as string) ?? ''"
                    density="compact"
                    hide-details
                    placeholder="e.g. main.cpp"
                    @update:model-value="v => update('filename', v)"
                  />
                </div>

                <div>
                  <div class="insp-label">Code</div>
                  <VTextarea
                    aria-label="Code"
                    :model-value="(p.code as string) ?? ''"
                    density="compact"
                    hide-details
                    rows="10"
                    placeholder="Paste your code here…"
                    class="font-mono text-xs"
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
              <div class="space-y-3">
                <div>
                  <div class="insp-label">Annotation layout</div>
                  <ChoiceBar
                    label="Annotation layout"
                    :model-value="(p.annotation_style as string) ?? 'sidebar'"
                    :options="ANNOTATION_LAYOUT_OPTIONS"
                    @update:model-value="v => update('annotation_style', v)"
                  />
                </div>

                <div>
                  <div class="insp-label">Line height</div>
                  <VSelect
                    aria-label="Line height"
                    :model-value="(p.line_height as number) ?? 1.65"
                    :items="LINE_HEIGHT_OPTIONS"
                    item-title="label"
                    item-value="value"
                    density="compact"
                    hide-details
                    @update:model-value="v => update('line_height', v)"
                  />
                </div>

                <SwitchRow
                  label="Show line numbers"
                  :on="p.line_numbers !== false"
                  @change="v => update('line_numbers', v)"
                />
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Annotations ──────────────────────────────────────────────── -->
          <VExpansionPanel :value="2">
            <VExpansionPanelTitle
              >Annotations<span class="insp-count">{{
                annotations().length
              }}</span></VExpansionPanelTitle
            >
            <div class="insp-actions">
              <button type="button" class="btn btn-sm" @click="addAnnotation">Add</button>
            </div>
            <VExpansionPanelText>
              <div class="pb-2">
                <div
                  v-if="annotations().length === 0"
                  class="text-[12px] text-b-muted text-center py-4 border border-dashed border-b-border rounded-brand"
                >
                  No annotations yet — click Add to start.
                </div>

                <VExpansionPanels v-else v-model="expandedAnns" multiple variant="accordion">
                  <VExpansionPanel
                    v-for="ann in annotations()"
                    :key="ann.id"
                    :value="ann.id"
                    elevation="0"
                    class="border border-b-border rounded-brand mb-1.5 overflow-hidden"
                  >
                    <VExpansionPanelTitle class="py-2 px-3 min-h-0">
                      <div class="flex items-center gap-2 flex-1 min-w-0">
                        <span
                          class="w-3 h-3 rounded-full shrink-0 ring-1 ring-white"
                          :style="{ backgroundColor: ann.color }"
                        />
                        <span class="text-[12px] font-mono text-b-muted shrink-0">
                          L{{ ann.line_start
                          }}{{
                            ann.line_end && ann.line_end !== ann.line_start
                              ? `–${ann.line_end}`
                              : ''
                          }}
                        </span>
                        <span class="text-[12px] text-b-ink2 truncate">{{
                          ann.label || 'Untitled'
                        }}</span>
                      </div>
                    </VExpansionPanelTitle>

                    <VExpansionPanelText>
                      <div class="space-y-2.5">
                        <!-- Line range -->
                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="insp-label">Start line</div>
                            <VTextField
                              aria-label="Start line"
                              :model-value="ann.line_start"
                              type="number"
                              min="1"
                              density="compact"
                              hide-details
                              @update:model-value="
                                v => updateAnnotation(ann.id, 'line_start', Math.max(1, Number(v)))
                              "
                            />
                          </div>
                          <div>
                            <div class="insp-label">
                              End line <span class="text-b-muted">(opt)</span>
                            </div>
                            <VTextField
                              aria-label="End line"
                              :model-value="ann.line_end ?? ''"
                              type="number"
                              min="1"
                              density="compact"
                              hide-details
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
                          <div class="insp-label">Label</div>
                          <VTextField
                            aria-label="Label"
                            :model-value="ann.label"
                            density="compact"
                            hide-details
                            placeholder="Short title"
                            @update:model-value="v => updateAnnotation(ann.id, 'label', v)"
                          />
                        </div>

                        <!-- Description -->
                        <div>
                          <div class="insp-label">
                            Description <span class="text-b-muted">(shown on hover)</span>
                          </div>
                          <VTextarea
                            aria-label="Description"
                            :model-value="ann.description ?? ''"
                            density="compact"
                            hide-details
                            rows="2"
                            auto-grow
                            placeholder="Longer explanation…"
                            @update:model-value="
                              v => updateAnnotation(ann.id, 'description', v || undefined)
                            "
                          />
                        </div>

                        <!-- Color -->
                        <div>
                          <div class="insp-label">Color</div>
                          <div class="flex items-center gap-2">
                            <div class="flex gap-1.5 flex-wrap">
                              <button
                                v-for="color in ANNOTATION_COLORS"
                                :key="color"
                                class="w-6 h-6 rounded-full ring-2 transition-colors"
                                :class="
                                  ann.color === color
                                    ? 'ring-b-subtle scale-110'
                                    : 'ring-transparent hover:ring-b-border2'
                                "
                                :style="{ backgroundColor: color }"
                                @click="updateAnnotation(ann.id, 'color', color)"
                              />
                            </div>
                            <input
                              aria-label="Color"
                              type="color"
                              :value="ann.color"
                              class="w-6 h-6 rounded-chip cursor-pointer border border-b-border p-0.5 shrink-0"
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
                          <button
                            type="button"
                            class="insp-action insp-danger"
                            @click="removeAnnotation(ann.id)"
                          >
                            Remove
                          </button>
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
