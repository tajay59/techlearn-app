<script setup lang="ts">
import { ref, computed } from 'vue'
import draggable from 'vuedraggable'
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

// ── Columns ────────────────────────────────────────────────────────────────────

const columns = computed({
  get: () => (p.value.columns as any[]) ?? [],
  set: val => update('columns', val),
})

const rows = computed({
  get: () => (p.value.rows as any[]) ?? [],
  set: val => update('rows', val),
})

function addColumn() {
  const key = `col_${Date.now()}`
  const label = `Column ${columns.value.length + 1}`
  update('columns', [...columns.value, { key, label, align: 'left', sortable: false, width: '' }])
  update(
    'rows',
    rows.value.map((r: any) => ({ ...r, [key]: '' })),
  )
}

function removeColumn(colKey: string) {
  update(
    'columns',
    columns.value.filter((c: any) => c.key !== colKey),
  )
  update(
    'rows',
    rows.value.map((r: any) => {
      const { [colKey]: _, ...rest } = r
      return rest
    }),
  )
}

function updateColumn(colKey: string, field: string, val: unknown) {
  update(
    'columns',
    columns.value.map((c: any) => (c.key === colKey ? { ...c, [field]: val } : c)),
  )
}

function renameColumnKey(oldKey: string, newKey: string) {
  const trimmed = newKey.trim().replace(/\s+/g, '_')
  if (!trimmed || trimmed === oldKey) return
  update(
    'columns',
    columns.value.map((c: any) => (c.key === oldKey ? { ...c, key: trimmed } : c)),
  )
  update(
    'rows',
    rows.value.map((r: any) => {
      const { [oldKey]: val, ...rest } = r
      return { ...rest, [trimmed]: val ?? '' }
    }),
  )
}

// ── Rows ───────────────────────────────────────────────────────────────────────

// WeakMap assigns stable drag keys to row objects without mutating the data
const rowKeyMap = new WeakMap<object, string>()
function getRowKey(row: object): string {
  if (!rowKeyMap.has(row)) rowKeyMap.set(row, crypto.randomUUID())
  return rowKeyMap.get(row)!
}

function addRow() {
  const newRow: Record<string, string> = {}
  columns.value.forEach((c: any) => {
    newRow[c.key] = ''
  })
  update('rows', [...rows.value, newRow])
}

function removeRow(idx: number) {
  const arr = [...rows.value]
  arr.splice(idx, 1)
  update('rows', arr)
}

function updateCell(rowIdx: number, colKey: string, val: string) {
  update(
    'rows',
    rows.value.map((r: any, i: number) => (i === rowIdx ? { ...r, [colKey]: val } : r)),
  )
}

// ── Column expand state ────────────────────────────────────────────────────────

const expandedCols = ref<Set<string>>(new Set())
function toggleCol(key: string) {
  const s = new Set(expandedCols.value)
  if (s.has(key)) s.delete(key)
  else s.add(key)
  expandedCols.value = s
}

// ── Padding / Margin ───────────────────────────────────────────────────────────

function hexFromProp(val: string | undefined, fallback = '#000000'): string {
  if (!val) return fallback
  if (val.startsWith('#') && (val.length === 7 || val.length === 4)) return val
  return fallback
}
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
        <VExpansionPanels multiple :model-value="['cols', 'data', 'settings', 'header']">
          <!-- ── Columns ──────────────────────────────────────────────────── -->
          <VExpansionPanel value="cols">
            <VExpansionPanelTitle>
              <div class="flex items-center justify-between w-full pr-2">
                <span
                  >Columns
                  <span class="text-gray-400 text-[11px] ml-1">({{ columns.length }})</span></span
                >
                <VBtn size="x-small" variant="tonal" color="primary" @click.stop="addColumn">
                  <AppIcon icon="add" class="text-[13px] mr-0.5" />
                  Add
                </VBtn>
              </div>
            </VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="pb-2">
                <div
                  v-if="columns.length === 0"
                  class="text-[11px] text-gray-400 text-center py-4 border border-dashed border-gray-200 rounded-xl"
                >
                  No columns yet. Click "Add" to start.
                </div>

                <draggable
                  v-else
                  v-model="columns"
                  item-key="key"
                  handle=".col-drag-handle"
                  animation="150"
                  class="space-y-1.5"
                >
                  <template #item="{ element: col }">
                    <div class="border border-gray-200 rounded-lg overflow-hidden">
                      <!-- Column header row -->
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
                          :title="expandedCols.has(col.key) ? 'Collapse' : 'Expand'"
                          @click="toggleCol(col.key)"
                        >
                          <AppIcon icon="expand_more" size="16" class="transition-transform" />
                        </button>
                        <button
                          class="p-0.5 rounded text-gray-300 hover:text-red-400 transition-colors"
                          title="Delete column"
                          @click="removeColumn(col.key)"
                        >
                          <AppIcon icon="delete" size="15" />
                        </button>
                      </div>

                      <!-- Column settings (expanded) -->
                      <div
                        v-if="expandedCols.has(col.key)"
                        class="px-2 pt-2 pb-2.5 space-y-2 border-t border-gray-100"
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
                            placeholder="Column name"
                            @update:model-value="v => updateColumn(col.key, 'label', v)"
                          />
                        </div>
                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="text-[10px] text-gray-400 mb-0.5">Key</div>
                            <VTextField
                              :model-value="col.key"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="col_key"
                              @change="
                                (e: Event) =>
                                  renameColumnKey(col.key, (e.target as HTMLInputElement).value)
                              "
                            />
                          </div>
                          <div>
                            <div class="text-[10px] text-gray-400 mb-0.5">Width</div>
                            <VTextField
                              :model-value="col.width ?? ''"
                              density="compact"
                              variant="solo-inverted"
                              flat
                              hide-details
                              class="border rounded-xl border-neutral-300 overflow-hidden"
                              placeholder="auto"
                              @update:model-value="v => updateColumn(col.key, 'width', v)"
                            />
                          </div>
                        </div>
                        <div>
                          <div class="text-[10px] text-gray-400 mb-1">Alignment</div>
                          <VBtnToggle
                            :model-value="col.align ?? 'left'"
                            mandatory
                            density="compact"
                            variant="outlined"
                            divided
                            rounded="lg"
                            class="w-full"
                            @update:model-value="v => updateColumn(col.key, 'align', v)"
                          >
                            <VBtn value="left" class="flex-1"
                              ><AppIcon icon="format_align_left" size="16"
                            /></VBtn>
                            <VBtn value="center" class="flex-1"
                              ><AppIcon icon="format_align_center" size="16"
                            /></VBtn>
                            <VBtn value="right" class="flex-1"
                              ><AppIcon icon="format_align_right" size="16"
                            /></VBtn>
                          </VBtnToggle>
                        </div>
                        <div class="flex items-center justify-between">
                          <span class="text-[11px] text-gray-600">Sortable</span>
                          <VSwitch
                            :model-value="col.sortable ?? false"
                            density="compact"
                            hide-details
                            color="primary"
                            inset
                            @update:model-value="v => updateColumn(col.key, 'sortable', v)"
                          />
                        </div>
                      </div>
                    </div>
                  </template>
                </draggable>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Data (spreadsheet grid) ──────────────────────────────────── -->
          <VExpansionPanel value="data">
            <VExpansionPanelTitle>
              <div class="flex items-center justify-between w-full pr-2">
                <span
                  >Data
                  <span class="text-gray-400 text-[11px] ml-1">({{ rows.length }} rows)</span></span
                >
                <VBtn
                  size="x-small"
                  variant="tonal"
                  color="primary"
                  :disabled="columns.length === 0"
                  @click.stop="addRow"
                >
                  <AppIcon icon="add" class="text-[13px] mr-0.5" />
                  Add row
                </VBtn>
              </div>
            </VExpansionPanelTitle>
            <VExpansionPanelText class="px-0!">
              <div
                v-if="columns.length === 0"
                class="text-[11px] text-gray-400 text-center py-4 px-4"
              >
                Add columns first to start entering data.
              </div>

              <div v-else class="pb-2">
                <div class="overflow-x-auto">
                  <table style="border-collapse: collapse; min-width: 100%">
                    <!-- Header -->
                    <thead>
                      <tr>
                        <th style="width: 28px"></th>
                        <th
                          v-for="col in columns"
                          :key="col.key"
                          class="text-[10px] font-semibold text-gray-500 uppercase tracking-wide whitespace-nowrap"
                          style="
                            padding: 4px 8px;
                            border-bottom: 2px solid #e5e7eb;
                            min-width: 110px;
                            text-align: left;
                          "
                        >
                          {{ col.label }}
                        </th>
                        <th style="width: 28px"></th>
                      </tr>
                    </thead>

                    <!-- Draggable rows -->
                    <draggable
                      v-model="rows"
                      :item-key="getRowKey"
                      tag="tbody"
                      handle=".row-drag-handle"
                      animation="150"
                    >
                      <template #item="{ element: row, index: ri }">
                        <tr class="group/row">
                          <td
                            style="width: 28px; padding: 2px 4px; border-bottom: 1px solid #f3f4f6"
                          >
                            <AppIcon
                              icon="drag_indicator"
                              size="16"
                              class="row-drag-handle cursor-grab text-gray-300 select-none block"
                              style="line-height: 1"
                            />
                          </td>
                          <td
                            v-for="col in columns"
                            :key="col.key"
                            style="padding: 0; border-bottom: 1px solid #f3f4f6; min-width: 110px"
                          >
                            <input
                              :value="row[col.key] ?? ''"
                              class="w-full bg-transparent text-xs text-gray-700 outline-none placeholder-gray-300 focus:bg-blue-50/40"
                              style="padding: 6px 8px"
                              placeholder="—"
                              @change="
                                updateCell(ri, col.key, ($event.target as HTMLInputElement).value)
                              "
                            />
                          </td>
                          <td
                            style="width: 28px; padding: 2px 4px; border-bottom: 1px solid #f3f4f6"
                          >
                            <button
                              class="opacity-0 group-hover/row:opacity-100 transition-opacity text-gray-300 hover:text-red-400"
                              title="Delete row"
                              @click="removeRow(ri)"
                            >
                              <AppIcon icon="delete" size="15" />
                            </button>
                          </td>
                        </tr>
                      </template>
                    </draggable>
                  </table>
                </div>

                <div
                  v-if="rows.length === 0"
                  class="text-[11px] text-gray-400 text-center py-3 border-t border-gray-100"
                >
                  No rows yet — click "Add row" to start.
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Table settings ────────────────────────────────────────────── -->
          <VExpansionPanel value="settings">
            <VExpansionPanelTitle>Table settings</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <div>
                  <div class="text-[10px] text-gray-400 mb-0.5">Caption</div>
                  <VTextField
                    :model-value="(p.caption as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="Table caption (optional)"
                    @update:model-value="v => update('caption', v)"
                  />
                </div>
                <div class="flex items-center justify-between">
                  <span class="text-[11px] text-gray-600">Sortable (global)</span>
                  <VSwitch
                    :model-value="!!p.sortable"
                    density="compact"
                    hide-details
                    color="primary"
                    inset
                    @update:model-value="v => update('sortable', v)"
                  />
                </div>
                <div class="flex items-center justify-between">
                  <span class="text-[11px] text-gray-600">Striped rows</span>
                  <VSwitch
                    :model-value="p.striped !== false"
                    density="compact"
                    hide-details
                    color="primary"
                    inset
                    @update:model-value="v => update('striped', v)"
                  />
                </div>
                <div class="flex items-center justify-between">
                  <span class="text-[11px] text-gray-600">Bordered cells</span>
                  <VSwitch
                    :model-value="!!p.bordered"
                    density="compact"
                    hide-details
                    color="primary"
                    inset
                    @update:model-value="v => update('bordered', v)"
                  />
                </div>
                <div class="flex items-center justify-between">
                  <span class="text-[11px] text-gray-600">Compact rows</span>
                  <VSwitch
                    :model-value="!!p.compact"
                    density="compact"
                    hide-details
                    color="primary"
                    inset
                    @update:model-value="v => update('compact', v)"
                  />
                </div>

                <VDivider class="my-1" />

                <div class="flex items-center justify-between">
                  <span class="text-[11px] text-gray-600">Search bar</span>
                  <VSwitch
                    :model-value="!!p.searchable"
                    density="compact"
                    hide-details
                    color="primary"
                    inset
                    @update:model-value="v => update('searchable', v)"
                  />
                </div>

                <div class="flex items-center justify-between">
                  <span class="text-[11px] text-gray-600">Multi-column sort</span>
                  <VSwitch
                    :model-value="!!p.multiSort"
                    density="compact"
                    hide-details
                    color="primary"
                    inset
                    @update:model-value="v => update('multiSort', v)"
                  />
                </div>

                <div class="flex items-center justify-between">
                  <span class="text-[11px] text-gray-600">Fixed header</span>
                  <VSwitch
                    :model-value="!!p.fixedHeader"
                    density="compact"
                    hide-details
                    color="primary"
                    inset
                    @update:model-value="v => update('fixedHeader', v)"
                  />
                </div>
                <div v-if="p.fixedHeader">
                  <div class="text-[10px] text-gray-400 mb-0.5">Table height</div>
                  <VTextField
                    :model-value="(p.tableHeight as string) ?? ''"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="400px"
                    @update:model-value="v => update('tableHeight', v)"
                  />
                </div>

                <div class="flex items-center justify-between">
                  <span class="text-[11px] text-gray-600">Pagination</span>
                  <VSwitch
                    :model-value="!!p.itemsPerPage"
                    density="compact"
                    hide-details
                    color="primary"
                    inset
                    @update:model-value="v => update('itemsPerPage', v ? 10 : 0)"
                  />
                </div>
                <div v-if="p.itemsPerPage">
                  <div class="text-[10px] text-gray-400 mb-0.5">Rows per page</div>
                  <VTextField
                    :model-value="String(p.itemsPerPage ?? 10)"
                    density="compact"
                    variant="solo-inverted"
                    flat
                    hide-details
                    class="border rounded-xl border-neutral-300 overflow-hidden"
                    placeholder="10"
                    @update:model-value="v => update('itemsPerPage', Number(v) || 10)"
                  />
                </div>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Header style ──────────────────────────────────────────────── -->
          <VExpansionPanel value="header">
            <VExpansionPanelTitle>Header style</VExpansionPanelTitle>
            <VExpansionPanelText>
              <div class="space-y-3 pb-2">
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Background color</div>
                  <div class="flex items-center gap-2">
                    <input
                      type="color"
                      :value="hexFromProp(p.headerBg, '#f9fafb')"
                      class="w-8 h-8 rounded cursor-pointer border border-gray-200 shrink-0 p-0.5"
                      @input="update('headerBg', ($event.target as HTMLInputElement).value)"
                    />
                    <VTextField
                      :model-value="(p.headerBg as string) ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="#f9fafb"
                      @update:model-value="v => update('headerBg', v)"
                    />
                  </div>
                  <VBtn
                    variant="plain"
                    size="x-small"
                    class="text-gray-400 px-0! mt-1"
                    @click="update('headerBg', '')"
                    >Reset to default</VBtn
                  >
                </div>
                <div>
                  <div class="text-[11px] text-gray-500 mb-1">Text color</div>
                  <div class="flex items-center gap-2">
                    <input
                      type="color"
                      :value="hexFromProp(p.headerColor, '#4b5563')"
                      class="w-8 h-8 rounded cursor-pointer border border-gray-200 shrink-0 p-0.5"
                      @input="update('headerColor', ($event.target as HTMLInputElement).value)"
                    />
                    <VTextField
                      :model-value="(p.headerColor as string) ?? ''"
                      density="compact"
                      variant="solo-inverted"
                      flat
                      hide-details
                      class="border rounded-xl border-neutral-300 overflow-hidden"
                      placeholder="#4b5563"
                      @update:model-value="v => update('headerColor', v)"
                    />
                  </div>
                  <VBtn
                    variant="plain"
                    size="x-small"
                    class="text-gray-400 px-0! mt-1"
                    @click="update('headerColor', '')"
                    >Reset to default</VBtn
                  >
                </div>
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
