<script setup lang="ts">
import { ref, computed } from 'vue'
import draggable from 'vuedraggable'
import type { AnyBlock } from '@/types/tutorial'
import type { ComparisonColumn, ComparisonRow, ComparisonCell } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'
import ChoiceBar from './parts/ChoiceBar.vue'
import SwitchRow from './parts/SwitchRow.vue'
import MoveButtons from './parts/MoveButtons.vue'
import { moved } from '@/utils/moved'

const props = defineProps<{ block: AnyBlock }>()
const builder = useBuilderStore()
const p = computed(() => props.block.props as Record<string, any>)

function update(key: string, value: unknown) {
  builder.updateProp(props.block.id, key, value)
}

const tab = ref('component')

// ── Columns ────────────────────────────────────────────────────────────────────

const columns = computed<ComparisonColumn[]>({
  get: () => (p.value.columns as ComparisonColumn[]) ?? [],
  set: val => {
    // When columns are reordered via drag, reorder every row's cells to match
    const oldOrder = columns.value.map(c => c.id)
    const newOrder = val.map(c => c.id)
    const reorderedRows = rows.value.map(row => ({
      ...row,
      cells: newOrder.map(id => {
        const oi = oldOrder.indexOf(id)
        return row.cells?.[oi] ?? { value: '' }
      }),
    }))
    update('columns', val)
    update('rows', reorderedRows)
  },
})

const rows = computed<ComparisonRow[]>({
  get: () => (p.value.rows as ComparisonRow[]) ?? [],
  set: val => update('rows', val),
})

// Expand state for column cards
const expandedCols = ref<Set<string>>(new Set())
function toggleCol(id: string) {
  const s = new Set(expandedCols.value)
  if (s.has(id)) s.delete(id)
  else s.add(id)
  expandedCols.value = s
}

// Per-column image picker
const colImagePickerIdx = ref<number | null>(null)

function updateColumn(id: string, field: string, val: unknown) {
  update(
    'columns',
    columns.value.map(c => (c.id === id ? { ...c, [field]: val } : c)),
  )
}

function addColumn() {
  const col: ComparisonColumn = {
    id: crypto.randomUUID(),
    label: `Column ${columns.value.length + 1}`,
  }
  update('columns', [...columns.value, col])
  // Append an empty cell to every existing row
  update(
    'rows',
    rows.value.map(row => ({
      ...row,
      cells: [...(row.cells ?? []), { value: '' }],
    })),
  )
}

function removeColumn(idx: number) {
  const next = columns.value.filter((_, i) => i !== idx)
  update('columns', next)
  update(
    'rows',
    rows.value.map(row => ({
      ...row,
      cells: (row.cells ?? []).filter((_, i) => i !== idx),
    })),
  )
}

// ── Rows ───────────────────────────────────────────────────────────────────────

const expandedRows = ref<Set<string>>(new Set())
function toggleRow(id: string) {
  const s = new Set(expandedRows.value)
  if (s.has(id)) s.delete(id)
  else s.add(id)
  expandedRows.value = s
}

function addRow() {
  const row: ComparisonRow = {
    id: crypto.randomUUID(),
    label: `Row ${rows.value.length + 1}`,
    unit: '',
    cells: columns.value.map(() => ({ value: '' })),
  }
  update('rows', [...rows.value, row])
}

function removeRow(idx: number) {
  update(
    'rows',
    rows.value.filter((_, i) => i !== idx),
  )
}

function updateRow(id: string, field: string, val: unknown) {
  update(
    'rows',
    rows.value.map(r => (r.id === id ? { ...r, [field]: val } : r)),
  )
}

function updateCell(rowId: string, ci: number, field: keyof ComparisonCell, val: unknown) {
  update(
    'rows',
    rows.value.map(r => {
      if (r.id !== rowId) return r
      const cells = [...(r.cells ?? [])]
      cells[ci] = { ...cells[ci], [field]: val }
      return { ...r, cells }
    }),
  )
}

// Stable drag keys for rows
const rowKeyMap = new WeakMap<object, string>()
function getRowKey(row: object): string {
  if (!rowKeyMap.has(row)) rowKeyMap.set(row, crypto.randomUUID())
  return rowKeyMap.get(row)!
}

// ── Highlight options ──────────────────────────────────────────────────────────

const HIGHLIGHT_OPTIONS = [
  { value: null, label: '—' },
  { value: 'best', label: '↑ Best' },
  { value: 'worst', label: '↓ Worst' },
]

const BADGE_COLOR_OPTIONS = [
  { label: 'None', value: '' },
  { label: 'Blue', value: 'primary' },
  { label: 'Green', value: 'success' },
  { label: 'Orange', value: 'warning' },
  { label: 'Red', value: 'error' },
  { label: 'Purple', value: 'secondary' },
]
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
          <!-- ── Settings ─────────────────────────────────────────────────── -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>Settings</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3">
                <div>
                  <div class="insp-label">Title</div>
                  <VTextField
                    aria-label="Title"
                    :model-value="(p.title as string) ?? ''"
                    density="compact"
                    hide-details
                    placeholder="e.g. Microcontroller Comparison"
                    @update:model-value="v => update('title', v || undefined)"
                  />
                </div>

                <SwitchRow
                  label="Show highlighting"
                  hint="Colour best/worst cells"
                  :on="p.show_highlight !== false"
                  @change="v => update('show_highlight', v ? undefined : false)"
                />

                <template v-if="p.show_highlight !== false">
                  <div class="grid grid-cols-2 gap-2">
                    <div>
                      <div class="insp-label">Best color</div>
                      <div class="flex items-center gap-1.5">
                        <input
                          aria-label="Best color"
                          type="color"
                          :value="p.highlight_best_color || '#dcfce7'"
                          class="w-7 h-7 rounded-chip cursor-pointer border border-b-border p-0.5 shrink-0"
                          @input="
                            update(
                              'highlight_best_color',
                              ($event.target as HTMLInputElement).value,
                            )
                          "
                        />
                        <VTextField
                          aria-label="Best color"
                          :model-value="(p.highlight_best_color as string) ?? '#dcfce7'"
                          density="compact"
                          hide-details
                          placeholder="#dcfce7"
                          @update:model-value="v => update('highlight_best_color', v)"
                        />
                      </div>
                    </div>
                    <div>
                      <div class="insp-label">Worst color</div>
                      <div class="flex items-center gap-1.5">
                        <input
                          aria-label="Worst color"
                          type="color"
                          :value="p.highlight_worst_color || '#fee2e2'"
                          class="w-7 h-7 rounded-chip cursor-pointer border border-b-border p-0.5 shrink-0"
                          @input="
                            update(
                              'highlight_worst_color',
                              ($event.target as HTMLInputElement).value,
                            )
                          "
                        />
                        <VTextField
                          aria-label="Worst color"
                          :model-value="(p.highlight_worst_color as string) ?? '#fee2e2'"
                          density="compact"
                          hide-details
                          placeholder="#fee2e2"
                          @update:model-value="v => update('highlight_worst_color', v)"
                        />
                      </div>
                    </div>
                  </div>
                </template>

                <SwitchRow
                  label="Sticky label column"
                  hint="Freeze first column on scroll"
                  :on="p.sticky_label_col !== false"
                  @change="v => update('sticky_label_col', v ? undefined : false)"
                />

                <SwitchRow
                  label="Striped rows"
                  :on="!!p.striped"
                  @change="v => update('striped', v || undefined)"
                />

                <SwitchRow
                  label="Show units"
                  hint="Display unit next to row label"
                  :on="p.show_units !== false"
                  @change="v => update('show_units', v ? undefined : false)"
                />
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Header style ──────────────────────────────────────────────── -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>Header style</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3">
                <div>
                  <div class="insp-label">Background</div>
                  <div class="flex items-center gap-1.5">
                    <input
                      aria-label="Background"
                      type="color"
                      :value="p.header_bg || '#f9fafb'"
                      class="w-7 h-7 rounded-chip cursor-pointer border border-b-border p-0.5 shrink-0"
                      @input="update('header_bg', ($event.target as HTMLInputElement).value)"
                    />
                    <VTextField
                      aria-label="Background"
                      :model-value="(p.header_bg as string) ?? ''"
                      density="compact"
                      hide-details
                      placeholder="#f9fafb"
                      @update:model-value="v => update('header_bg', v)"
                    />
                    <button type="button" class="insp-action" @click="update('header_bg', '')">
                      Reset
                    </button>
                  </div>
                </div>
                <div>
                  <div class="insp-label">Text color</div>
                  <div class="flex items-center gap-1.5">
                    <input
                      aria-label="Text color"
                      type="color"
                      :value="p.header_color || '#374151'"
                      class="w-7 h-7 rounded-chip cursor-pointer border border-b-border p-0.5 shrink-0"
                      @input="update('header_color', ($event.target as HTMLInputElement).value)"
                    />
                    <VTextField
                      aria-label="Text color"
                      :model-value="(p.header_color as string) ?? ''"
                      density="compact"
                      hide-details
                      placeholder="#374151"
                      @update:model-value="v => update('header_color', v)"
                    />
                    <button type="button" class="insp-action" @click="update('header_color', '')">
                      Reset
                    </button>
                  </div>
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Columns ───────────────────────────────────────────────────── -->
          <VExpansionPanel :value="2">
            <VExpansionPanelTitle
              >Columns<span class="insp-count">{{ columns.length }}</span></VExpansionPanelTitle
            >
            <div class="insp-actions">
              <button type="button" class="btn btn-sm" @click="addColumn">Add</button>
            </div>
            <VExpansionPanelText>
              <div class="pb-2">
                <div
                  v-if="columns.length === 0"
                  class="text-[12px] text-b-muted text-center py-4 border border-dashed border-b-border rounded-brand"
                >
                  No columns yet — click Add to start.
                </div>

                <draggable
                  v-else
                  v-model="columns"
                  item-key="id"
                  handle=".col-drag-handle"
                  animation="150"
                  class="space-y-1.5"
                >
                  <template #item="{ element: col, index: ci }">
                    <div class="border border-b-border rounded-brand overflow-hidden">
                      <!-- Card header -->
                      <div class="flex items-center gap-1.5 px-2 py-1.5 bg-b-surface">
                        <AppIcon
                          icon="drag_indicator"
                          size="16"
                          class="col-drag-handle cursor-grab text-b-muted select-none"
                        />
                        <span class="flex-1 text-xs text-b-ink2 truncate font-medium">{{
                          col.label || 'Untitled'
                        }}</span>
                        <MoveButtons
                          :index="ci"
                          :count="columns.length"
                          @move="by => (columns = moved(columns, ci, by))"
                        />
                        <button
                          type="button"
                          class="insp-icon"
                          title="Column settings"
                          aria-label="Column settings"
                          :aria-expanded="expandedCols.has(col.id)"
                          @click="toggleCol(col.id)"
                        >
                          <AppIcon icon="expand_more" size="16" />
                        </button>
                        <button
                          type="button"
                          class="insp-icon insp-remove"
                          title="Remove column"
                          aria-label="Remove column"
                          @click="removeColumn(ci)"
                        >
                          <AppIcon icon="delete" size="16" />
                        </button>
                      </div>

                      <!-- Expanded fields -->
                      <div
                        v-if="expandedCols.has(col.id)"
                        class="px-3 pt-2 pb-3 space-y-2 border-t border-b-border"
                      >
                        <div>
                          <div class="insp-label">Label</div>
                          <VTextField
                            aria-label="Label"
                            :model-value="col.label"
                            density="compact"
                            hide-details
                            placeholder="e.g. ATmega328P"
                            @update:model-value="v => updateColumn(col.id, 'label', v)"
                          />
                        </div>

                        <div>
                          <div class="insp-label">Subtitle</div>
                          <VTextField
                            aria-label="Subtitle"
                            :model-value="col.subtitle ?? ''"
                            density="compact"
                            hide-details
                            placeholder="e.g. 8-bit AVR"
                            @update:model-value="
                              v => updateColumn(col.id, 'subtitle', v || undefined)
                            "
                          />
                        </div>

                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="insp-label">Badge text</div>
                            <VTextField
                              aria-label="Badge text"
                              :model-value="col.badge ?? ''"
                              density="compact"
                              hide-details
                              placeholder="e.g. Recommended"
                              @update:model-value="
                                v => updateColumn(col.id, 'badge', v || undefined)
                              "
                            />
                          </div>
                          <div>
                            <div class="insp-label">Badge color</div>
                            <VSelect
                              aria-label="Badge color"
                              :model-value="col.badge_color ?? ''"
                              :items="BADGE_COLOR_OPTIONS"
                              item-title="label"
                              item-value="value"
                              density="compact"
                              hide-details
                              @update:model-value="
                                v => updateColumn(col.id, 'badge_color', v || undefined)
                              "
                            />
                          </div>
                        </div>

                        <!-- Column image -->
                        <div>
                          <div class="insp-label">
                            Header image <span class="text-b-muted">(full-width banner)</span>
                          </div>
                          <div
                            v-if="col.image_asset_id"
                            class="relative rounded-brand overflow-hidden border border-b-border mb-1.5"
                          >
                            <img
                              :src="`/media/${col.image_asset_id}`"
                              class="w-full object-cover"
                              style="height: 60px"
                              alt=""
                            />
                            <button
                              type="button"
                              class="insp-icon insp-remove absolute top-1 right-1 bg-b-card"
                              title="Clear image"
                              aria-label="Clear image"
                              @click="updateColumn(col.id, 'image_asset_id', undefined)"
                            >
                              <AppIcon icon="close" size="16" />
                            </button>
                          </div>
                          <button
                            type="button"
                            class="btn btn-sm w-full"
                            @click="colImagePickerIdx = ci"
                          >
                            <AppIcon icon="image" size="16" />{{
                              col.image_asset_id ? 'Change image…' : 'Add banner image…'
                            }}
                          </button>
                          <AssetPickerDialog
                            :model-value="colImagePickerIdx === ci"
                            :types="['image']"
                            :current-value="col.image_asset_id ?? undefined"
                            :tutorial-id="builder.tutorialId ?? undefined"
                            :block-id="block.id"
                            @update:model-value="
                              v => {
                                if (!v) colImagePickerIdx = null
                              }
                            "
                            @select="
                              id => {
                                updateColumn(col.id, 'image_asset_id', id)
                                colImagePickerIdx = null
                              }
                            "
                          />
                        </div>
                      </div>
                    </div>
                  </template>
                </draggable>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Rows ──────────────────────────────────────────────────────── -->
          <VExpansionPanel :value="3">
            <VExpansionPanelTitle
              >Rows<span class="insp-count">{{ rows.length }}</span></VExpansionPanelTitle
            >
            <div class="insp-actions">
              <button
                type="button"
                class="btn btn-sm"
                :disabled="columns.length === 0"
                @click="addRow"
              >
                Add
              </button>
            </div>
            <VExpansionPanelText>
              <div class="pb-2">
                <div
                  v-if="columns.length === 0"
                  class="text-[12px] text-b-muted text-center py-4 border border-dashed border-b-border rounded-brand"
                >
                  Add columns first.
                </div>

                <template v-else>
                  <div
                    v-if="rows.length === 0"
                    class="text-[12px] text-b-muted text-center py-4 border border-dashed border-b-border rounded-brand"
                  >
                    No rows yet — click Add to start.
                  </div>

                  <draggable
                    v-else
                    v-model="rows"
                    :item-key="getRowKey"
                    handle=".row-drag-handle"
                    animation="150"
                    class="space-y-1.5"
                  >
                    <template #item="{ element: row, index: ri }">
                      <div class="border border-b-border rounded-brand overflow-hidden">
                        <!-- Row card header -->
                        <div class="flex items-center gap-1.5 px-2 py-1.5 bg-b-surface">
                          <AppIcon
                            icon="drag_indicator"
                            size="16"
                            class="row-drag-handle cursor-grab text-b-muted select-none"
                          />
                          <span class="flex-1 text-xs text-b-ink2 truncate font-medium">
                            {{ row.label || 'Untitled row' }}
                            <span v-if="row.unit" class="text-b-muted font-normal ml-1"
                              >({{ row.unit }})</span
                            >
                          </span>
                          <MoveButtons
                            :index="ri"
                            :count="rows.length"
                            @move="by => (rows = moved(rows, ri, by))"
                          />
                          <button
                            type="button"
                            class="insp-icon"
                            title="Row settings"
                            aria-label="Row settings"
                            :aria-expanded="expandedRows.has(row.id)"
                            @click="toggleRow(row.id)"
                          >
                            <AppIcon icon="expand_more" size="16" />
                          </button>
                          <button
                            type="button"
                            class="insp-icon insp-remove"
                            title="Remove row"
                            aria-label="Remove row"
                            @click="removeRow(ri)"
                          >
                            <AppIcon icon="delete" size="16" />
                          </button>
                        </div>

                        <!-- Expanded row editor -->
                        <div
                          v-if="expandedRows.has(row.id)"
                          class="px-3 pt-2 pb-3 space-y-2 border-t border-b-border"
                        >
                          <div class="grid grid-cols-2 gap-2">
                            <div>
                              <div class="insp-label">Row label</div>
                              <VTextField
                                aria-label="Row label"
                                :model-value="row.label"
                                density="compact"
                                hide-details
                                placeholder="e.g. Clock Speed"
                                @update:model-value="v => updateRow(row.id, 'label', v)"
                              />
                            </div>
                            <div>
                              <div class="insp-label">Unit</div>
                              <VTextField
                                aria-label="Unit"
                                :model-value="row.unit ?? ''"
                                density="compact"
                                hide-details
                                placeholder="e.g. MHz"
                                @update:model-value="v => updateRow(row.id, 'unit', v || undefined)"
                              />
                            </div>
                          </div>

                          <!-- Cells -->
                          <div class="pt-1 space-y-2">
                            <div class="insp-label">Cell values</div>
                            <div
                              v-for="(col, ci) in columns"
                              :key="col.id"
                              class="rounded-brand border border-b-border bg-b-surface px-2.5 py-2 space-y-1.5"
                            >
                              <div class="text-[12px] font-semibold text-b-muted truncate">
                                {{ col.label }}
                              </div>
                              <VTextField
                                :model-value="row.cells?.[ci]?.value ?? ''"
                                density="compact"
                                hide-details
                                class="bg-b-card"
                                placeholder="Value (markdown supported)"
                                @update:model-value="v => updateCell(row.id, ci, 'value', v)"
                              />
                              <ChoiceBar
                                label="Highlight"
                                :model-value="row.cells?.[ci]?.highlight ?? null"
                                :options="HIGHLIGHT_OPTIONS"
                                optional
                                @update:model-value="v => updateCell(row.id, ci, 'highlight', v)"
                              />
                            </div>
                          </div>
                        </div>
                      </div>
                    </template>
                  </draggable>
                </template>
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
