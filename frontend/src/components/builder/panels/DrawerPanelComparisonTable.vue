<script setup lang="ts">
import { ref, computed } from 'vue'
import draggable from 'vuedraggable'
import type { AnyBlock } from '@/types/tutorial'
import type { ComparisonColumn, ComparisonRow, ComparisonCell } from '@/types/blocks'
import { useBuilderStore } from '@/stores/builder'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import PanelContainerStyle from './PanelContainerStyle.vue'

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
          <!-- ── Settings ─────────────────────────────────────────────────── -->
          <VExpansionPanel :value="0">
            <VExpansionPanelTitle>Settings</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <div>
                  <div class="text-[10px] text-gray-400 mb-1">Title</div>
                  <VTextField
                    :model-value="(p.title as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="e.g. Microcontroller Comparison"
                    @update:model-value="v => update('title', v || undefined)"
                  />
                </div>

                <div class="flex items-center justify-between py-0.5">
                  <div>
                    <span class="text-[13px] text-gray-700">Show highlighting</span>
                    <p class="text-[10px] text-gray-400">Colour best/worst cells</p>
                  </div>
                  <VSwitch
                    :model-value="p.show_highlight !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('show_highlight', v ? undefined : false)"
                    inset
                  />
                </div>

                <template v-if="p.show_highlight !== false">
                  <div class="grid grid-cols-2 gap-2">
                    <div>
                      <div class="text-[10px] text-gray-400 mb-1">Best color</div>
                      <div class="flex items-center gap-1.5">
                        <input
                          type="color"
                          :value="p.highlight_best_color || '#dcfce7'"
                          class="w-7 h-7 rounded cursor-pointer border border-gray-200 p-0.5 shrink-0"
                          @input="
                            update(
                              'highlight_best_color',
                              ($event.target as HTMLInputElement).value,
                            )
                          "
                        />
                        <VTextField
                          :model-value="(p.highlight_best_color as string) ?? '#dcfce7'"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="#dcfce7"
                          @update:model-value="v => update('highlight_best_color', v)"
                        />
                      </div>
                    </div>
                    <div>
                      <div class="text-[10px] text-gray-400 mb-1">Worst color</div>
                      <div class="flex items-center gap-1.5">
                        <input
                          type="color"
                          :value="p.highlight_worst_color || '#fee2e2'"
                          class="w-7 h-7 rounded cursor-pointer border border-gray-200 p-0.5 shrink-0"
                          @input="
                            update(
                              'highlight_worst_color',
                              ($event.target as HTMLInputElement).value,
                            )
                          "
                        />
                        <VTextField
                          :model-value="(p.highlight_worst_color as string) ?? '#fee2e2'"
                          density="compact"
                          variant="solo-inverted"
                          flat
                          hide-details
                          class="border rounded-xl border-neutral-300 overflow-hidden"
                          placeholder="#fee2e2"
                          @update:model-value="v => update('highlight_worst_color', v)"
                        />
                      </div>
                    </div>
                  </div>
                </template>

                <div class="flex items-center justify-between py-0.5">
                  <div>
                    <span class="text-[13px] text-gray-700">Sticky label column</span>
                    <p class="text-[10px] text-gray-400">Freeze first column on scroll</p>
                  </div>
                  <VSwitch
                    :model-value="p.sticky_label_col !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('sticky_label_col', v ? undefined : false)"
                    inset
                  />
                </div>

                <div class="flex items-center justify-between py-0.5">
                  <div>
                    <span class="text-[13px] text-gray-700">Striped rows</span>
                  </div>
                  <VSwitch
                    :model-value="!!p.striped"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('striped', v || undefined)"
                    inset
                  />
                </div>

                <div class="flex items-center justify-between py-0.5">
                  <div>
                    <span class="text-[13px] text-gray-700">Show units</span>
                    <p class="text-[10px] text-gray-400">Display unit next to row label</p>
                  </div>
                  <VSwitch
                    :model-value="p.show_units !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    @update:model-value="v => update('show_units', v ? undefined : false)"
                    inset
                  />
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Header style ──────────────────────────────────────────────── -->
          <VExpansionPanel :value="1">
            <VExpansionPanelTitle>Header style</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <div>
                  <div class="text-[10px] text-gray-400 mb-1">Background</div>
                  <div class="flex items-center gap-1.5">
                    <input
                      type="color"
                      :value="p.header_bg || '#f9fafb'"
                      class="w-7 h-7 rounded cursor-pointer border border-gray-200 p-0.5 shrink-0"
                      @input="update('header_bg', ($event.target as HTMLInputElement).value)"
                    />
                    <VTextField
                      :model-value="(p.header_bg as string) ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="#f9fafb"
                      @update:model-value="v => update('header_bg', v)"
                    />
                    <VBtn
                      variant="plain"
                      size="x-small"
                      class="text-gray-400 shrink-0"
                      @click="update('header_bg', '')"
                      >Reset</VBtn
                    >
                  </div>
                </div>
                <div>
                  <div class="text-[10px] text-gray-400 mb-1">Text color</div>
                  <div class="flex items-center gap-1.5">
                    <input
                      type="color"
                      :value="p.header_color || '#374151'"
                      class="w-7 h-7 rounded cursor-pointer border border-gray-200 p-0.5 shrink-0"
                      @input="update('header_color', ($event.target as HTMLInputElement).value)"
                    />
                    <VTextField
                      :model-value="(p.header_color as string) ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="#374151"
                      @update:model-value="v => update('header_color', v)"
                    />
                    <VBtn
                      variant="plain"
                      size="x-small"
                      class="text-gray-400 shrink-0"
                      @click="update('header_color', '')"
                      >Reset</VBtn
                    >
                  </div>
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Columns ───────────────────────────────────────────────────── -->
          <VExpansionPanel :value="2">
            <VExpansionPanelTitle>
              <div class="flex items-center justify-between w-full pr-2">
                <span>
                  Columns
                  <VChip size="x-small" class="ml-1.5" color="primary" variant="tonal">{{
                    columns.length
                  }}</VChip>
                </span>
                <VBtn size="x-small" variant="tonal" color="primary" @click.stop="addColumn">
                  <AppIcon icon="add" class="text-[13px] mr-0.5" />Add
                </VBtn>
              </div>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="pb-2">
                <div
                  v-if="columns.length === 0"
                  class="text-[11px] text-gray-400 text-center py-4 border border-dashed border-gray-200 rounded-xl"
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
                    <div class="border border-gray-200 rounded-xl overflow-hidden">
                      <!-- Card header -->
                      <div class="flex items-center gap-1.5 px-2 py-1.5 bg-gray-50">
                        <AppIcon
                          icon="drag_indicator"
                          size="16"
                          class="col-drag-handle cursor-grab text-gray-300 select-none"
                        />
                        <span class="flex-1 text-xs text-gray-700 truncate font-medium">{{
                          col.label || 'Untitled'
                        }}</span>
                        <button
                          class="p-0.5 rounded text-gray-400 hover:text-gray-600 transition-colors"
                          @click="toggleCol(col.id)"
                        >
                          <AppIcon
                            icon="expand_more"
                            size="16"
                            class="transition-transform block"
                          />
                        </button>
                        <button
                          class="p-0.5 rounded text-gray-300 hover:text-red-400 transition-colors"
                          @click="removeColumn(ci)"
                        >
                          <AppIcon icon="delete" size="15" />
                        </button>
                      </div>

                      <!-- Expanded fields -->
                      <div
                        v-if="expandedCols.has(col.id)"
                        class="px-3 pt-2 pb-3 space-y-2 border-t border-gray-100"
                      >
                        <div>
                          <div class="text-[10px] text-gray-400 mb-0.5">Label</div>
                          <VTextField
                            :model-value="col.label"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            class="border rounded-xl border-neutral-300 overflow-hidden"
                            placeholder="e.g. ATmega328P"
                            @update:model-value="v => updateColumn(col.id, 'label', v)"
                          />
                        </div>

                        <div>
                          <div class="text-[10px] text-gray-400 mb-0.5">Subtitle</div>
                          <VTextField
                            :model-value="col.subtitle ?? ''"
                            density="compact"
                            variant="solo-inverted"
                            flat
                            hide-details
                            class="border rounded-xl border-neutral-300 overflow-hidden"
                            placeholder="e.g. 8-bit AVR"
                            @update:model-value="
                              v => updateColumn(col.id, 'subtitle', v || undefined)
                            "
                          />
                        </div>

                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="text-[10px] text-gray-400 mb-0.5">Badge text</div>
                            <VTextField
                              :model-value="col.badge ?? ''"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="e.g. Recommended"
                              @update:model-value="
                                v => updateColumn(col.id, 'badge', v || undefined)
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[10px] text-gray-400 mb-0.5">Badge color</div>
                            <VSelect
                              :model-value="col.badge_color ?? ''"
                              :items="BADGE_COLOR_OPTIONS"
                              item-title="label"
                              item-value="value"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              @update:model-value="
                                v => updateColumn(col.id, 'badge_color', v || undefined)
                              "
                            />
                          </div>
                        </div>

                        <!-- Column image -->
                        <div>
                          <div class="text-[10px] text-gray-400 mb-1">
                            Header image <span class="text-gray-300">(full-width banner)</span>
                          </div>
                          <div
                            v-if="col.image_asset_id"
                            class="relative rounded-lg overflow-hidden border border-gray-200 mb-1.5"
                          >
                            <img
                              :src="`/media/${col.image_asset_id}`"
                              class="w-full object-cover"
                              style="height: 60px"
                              alt=""
                            />
                            <VBtn
                              icon
                              size="x-small"
                              variant="elevated"
                              class="absolute top-1 right-1 bg-white! text-gray-500"
                              @click="updateColumn(col.id, 'image_asset_id', undefined)"
                            >
                              <AppIcon icon="close" class="text-[12px]" />
                            </VBtn>
                          </div>
                          <VBtn
                            variant="outlined"
                            size="x-small"
                            class="w-full border-neutral-300 text-gray-600 justify-start"
                            @click="colImagePickerIdx = ci"
                          >
                            <AppIcon icon="image" class="text-[14px] mr-1.5" />
                            {{ col.image_asset_id ? 'Change image…' : 'Add banner image…' }}
                          </VBtn>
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
            <VExpansionPanelTitle>
              <div class="flex items-center justify-between w-full pr-2">
                <span>
                  Rows
                  <VChip size="x-small" class="ml-1.5" color="primary" variant="tonal">{{
                    rows.length
                  }}</VChip>
                </span>
                <VBtn
                  size="x-small"
                  variant="tonal"
                  color="primary"
                  :disabled="columns.length === 0"
                  @click.stop="addRow"
                >
                  <AppIcon icon="add" class="text-[13px] mr-0.5" />Add
                </VBtn>
              </div>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="pb-2">
                <div
                  v-if="columns.length === 0"
                  class="text-[11px] text-gray-400 text-center py-4 border border-dashed border-gray-200 rounded-xl"
                >
                  Add columns first.
                </div>

                <template v-else>
                  <div
                    v-if="rows.length === 0"
                    class="text-[11px] text-gray-400 text-center py-4 border border-dashed border-gray-200 rounded-xl"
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
                      <div class="border border-gray-200 rounded-xl overflow-hidden">
                        <!-- Row card header -->
                        <div class="flex items-center gap-1.5 px-2 py-1.5 bg-gray-50">
                          <AppIcon
                            icon="drag_indicator"
                            size="16"
                            class="row-drag-handle cursor-grab text-gray-300 select-none"
                          />
                          <span class="flex-1 text-xs text-gray-700 truncate font-medium">
                            {{ row.label || 'Untitled row' }}
                            <span v-if="row.unit" class="text-gray-400 font-normal ml-1"
                              >({{ row.unit }})</span
                            >
                          </span>
                          <button
                            class="p-0.5 rounded text-gray-400 hover:text-gray-600 transition-colors"
                            @click="toggleRow(row.id)"
                          >
                            <AppIcon
                              icon="expand_more"
                              size="16"
                              class="transition-transform block"
                            />
                          </button>
                          <button
                            class="p-0.5 rounded text-gray-300 hover:text-red-400 transition-colors"
                            @click="removeRow(ri)"
                          >
                            <AppIcon icon="delete" size="15" />
                          </button>
                        </div>

                        <!-- Expanded row editor -->
                        <div
                          v-if="expandedRows.has(row.id)"
                          class="px-3 pt-2 pb-3 space-y-2 border-t border-gray-100"
                        >
                          <div class="grid grid-cols-2 gap-2">
                            <div>
                              <div class="text-[10px] text-gray-400 mb-0.5">Row label</div>
                              <VTextField
                                :model-value="row.label"
                                density="compact"
                                variant="solo-inverted"
                                flat
                                hide-details
                                class="border rounded-xl border-neutral-300 overflow-hidden"
                                placeholder="e.g. Clock Speed"
                                @update:model-value="v => updateRow(row.id, 'label', v)"
                              />
                            </div>
                            <div>
                              <div class="text-[10px] text-gray-400 mb-0.5">Unit</div>
                              <VTextField
                                :model-value="row.unit ?? ''"
                                density="compact"
                                variant="solo-inverted"
                                flat
                                hide-details
                                class="border rounded-xl border-neutral-300 overflow-hidden"
                                placeholder="e.g. MHz"
                                @update:model-value="v => updateRow(row.id, 'unit', v || undefined)"
                              />
                            </div>
                          </div>

                          <!-- Cells -->
                          <div class="pt-1 space-y-2">
                            <div class="text-[10px] text-gray-400 uppercase tracking-wide">
                              Cell values
                            </div>
                            <div
                              v-for="(col, ci) in columns"
                              :key="col.id"
                              class="rounded-lg border border-gray-100 bg-gray-50 px-2.5 py-2 space-y-1.5"
                            >
                              <div class="text-[10px] font-semibold text-gray-500 truncate">
                                {{ col.label }}
                              </div>
                              <VTextField
                                :model-value="row.cells?.[ci]?.value ?? ''"
                                density="compact"
                                variant="solo-inverted"
                                flat
                                hide-details
                                class="border rounded-lg border-neutral-300 overflow-hidden bg-white"
                                placeholder="Value (markdown supported)"
                                @update:model-value="v => updateCell(row.id, ci, 'value', v)"
                              />
                              <VBtnToggle
                                :model-value="row.cells?.[ci]?.highlight ?? null"
                                density="compact"
                                variant="outlined"
                                divided
                                rounded="lg"
                                class="w-full"
                                @update:model-value="v => updateCell(row.id, ci, 'highlight', v)"
                              >
                                <VBtn
                                  v-for="opt in HIGHLIGHT_OPTIONS"
                                  :key="String(opt.value)"
                                  :value="opt.value"
                                  class="flex-1 text-[11px]"
                                  :color="
                                    opt.value === 'best'
                                      ? 'success'
                                      : opt.value === 'worst'
                                        ? 'error'
                                        : undefined
                                  "
                                >
                                  {{ opt.label }}
                                </VBtn>
                              </VBtnToggle>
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
