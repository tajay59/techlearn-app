<script setup lang="ts">
import { ref, computed } from 'vue'
import draggable from 'vuedraggable'
import type { AnyBlock } from '@/types/tutorial'
import { useBuilderStore } from '@/stores/builder'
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

const ALIGNMENT_OPTIONS = [
  { value: 'left', label: 'Left', icon: 'format_align_left' },
  { value: 'center', label: 'Centre', icon: 'format_align_center' },
  { value: 'right', label: 'Right', icon: 'format_align_right' },
] as const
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
                  <template #item="{ element: col, index: ci }">
                    <div class="border border-b-border rounded-brand overflow-hidden">
                      <!-- Column header row -->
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
                          :title="expandedCols.has(col.key) ? 'Collapse' : 'Expand'"
                          :aria-label="expandedCols.has(col.key) ? 'Collapse' : 'Expand'"
                          :aria-expanded="expandedCols.has(col.key)"
                          @click="toggleCol(col.key)"
                        >
                          <AppIcon icon="expand_more" size="16" />
                        </button>
                        <button
                          type="button"
                          class="insp-icon insp-remove"
                          title="Delete column"
                          aria-label="Delete column"
                          @click="removeColumn(col.key)"
                        >
                          <AppIcon icon="delete" size="16" />
                        </button>
                      </div>

                      <!-- Column settings (expanded) -->
                      <div
                        v-if="expandedCols.has(col.key)"
                        class="px-2 pt-2 pb-2.5 space-y-2 border-t border-b-border"
                      >
                        <div>
                          <div class="insp-label">Label</div>
                          <VTextField
                            aria-label="Label"
                            :model-value="col.label"
                            density="compact"
                            hide-details
                            placeholder="Column name"
                            @update:model-value="v => updateColumn(col.key, 'label', v)"
                          />
                        </div>
                        <div class="grid grid-cols-2 gap-2">
                          <div>
                            <div class="insp-label">Key</div>
                            <VTextField
                              aria-label="Key"
                              :model-value="col.key"
                              density="compact"
                              hide-details
                              placeholder="col_key"
                              @change="
                                (e: Event) =>
                                  renameColumnKey(col.key, (e.target as HTMLInputElement).value)
                              "
                            />
                          </div>
                          <div>
                            <div class="insp-label">Width</div>
                            <VTextField
                              aria-label="Width"
                              :model-value="col.width ?? ''"
                              density="compact"
                              hide-details
                              placeholder="auto"
                              @update:model-value="v => updateColumn(col.key, 'width', v)"
                            />
                          </div>
                        </div>
                        <div>
                          <div class="insp-label">Alignment</div>
                          <ChoiceBar
                            label="Alignment"
                            :model-value="col.align ?? 'left'"
                            :options="ALIGNMENT_OPTIONS"
                            icons-only
                            @update:model-value="v => updateColumn(col.key, 'align', v)"
                          />
                        </div>
                        <SwitchRow
                          label="Sortable"
                          :on="col.sortable ?? false"
                          @change="v => updateColumn(col.key, 'sortable', v)"
                        />
                      </div>
                    </div>
                  </template>
                </draggable>
              </div>
            </VExpansionPanelText>
          </VExpansionPanel>

          <!-- ── Data (spreadsheet grid) ──────────────────────────────────── -->
          <VExpansionPanel value="data">
            <VExpansionPanelTitle
              >Data<span class="insp-count">{{ rows.length }}</span></VExpansionPanelTitle
            >
            <div class="insp-actions">
              <button
                type="button"
                class="btn btn-sm"
                :disabled="columns.length === 0"
                @click="addRow"
              >
                Add row
              </button>
            </div>
            <VExpansionPanelText class="px-0!">
              <div
                v-if="columns.length === 0"
                class="text-[12px] text-b-muted text-center py-4 px-4"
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
                          class="text-[12.5px] font-semibold text-b-ink2 whitespace-nowrap"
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
                              class="row-drag-handle cursor-grab text-b-muted select-none block"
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
                              :aria-label="`${col.label || 'Untitled'}, row ${ri + 1}`"
                              class="w-full bg-transparent text-xs text-b-ink2 outline-none placeholder-b-muted focus:bg-brand/8"
                              style="padding: 6px 8px"
                              placeholder="—"
                              @change="
                                updateCell(ri, col.key, ($event.target as HTMLInputElement).value)
                              "
                            />
                          </td>
                          <td
                            class="whitespace-nowrap"
                            style="padding: 2px 4px; border-bottom: 1px solid #f3f4f6"
                          >
                            <MoveButtons
                              :index="ri"
                              :count="rows.length"
                              @move="by => (rows = moved(rows, ri, by))"
                            /><button
                              type="button"
                              class="insp-icon insp-remove"
                              title="Delete row"
                              aria-label="Delete row"
                              @click="removeRow(ri)"
                            >
                              <AppIcon icon="delete" size="16" />
                            </button>
                          </td>
                        </tr>
                      </template>
                    </draggable>
                  </table>
                </div>

                <div
                  v-if="rows.length === 0"
                  class="text-[12px] text-b-muted text-center py-3 border-t border-b-border"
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
              <div class="space-y-3">
                <div>
                  <div class="insp-label">Caption</div>
                  <VTextField
                    aria-label="Caption"
                    :model-value="(p.caption as string) ?? ''"
                    density="compact"
                    hide-details
                    placeholder="Table caption (optional)"
                    @update:model-value="v => update('caption', v)"
                  />
                </div>
                <SwitchRow
                  label="Sortable (global)"
                  :on="!!p.sortable"
                  @change="v => update('sortable', v)"
                />
                <SwitchRow
                  label="Striped rows"
                  :on="!!p.striped"
                  @change="v => update('striped', v)"
                />
                <SwitchRow
                  label="Bordered cells"
                  :on="!!p.bordered"
                  @change="v => update('bordered', v)"
                />
                <SwitchRow
                  label="Compact rows"
                  :on="!!p.compact"
                  @change="v => update('compact', v)"
                />

                <VDivider class="my-1" />

                <SwitchRow
                  label="Search bar"
                  :on="!!p.searchable"
                  @change="v => update('searchable', v)"
                />

                <SwitchRow
                  label="Multi-column sort"
                  :on="!!p.multiSort"
                  @change="v => update('multiSort', v)"
                />

                <SwitchRow
                  label="Fixed header"
                  :on="!!p.fixedHeader"
                  @change="v => update('fixedHeader', v)"
                />
                <div v-if="p.fixedHeader">
                  <div class="insp-label">Table height</div>
                  <VTextField
                    aria-label="Table height"
                    :model-value="(p.tableHeight as string) ?? ''"
                    density="compact"
                    hide-details
                    placeholder="400px"
                    @update:model-value="v => update('tableHeight', v)"
                  />
                </div>

                <SwitchRow
                  label="Pagination"
                  :on="!!p.itemsPerPage"
                  @change="v => update('itemsPerPage', v ? 10 : 0)"
                />
                <div v-if="p.itemsPerPage">
                  <div class="insp-label">Rows per page</div>
                  <VTextField
                    aria-label="Rows per page"
                    :model-value="String(p.itemsPerPage ?? 10)"
                    density="compact"
                    hide-details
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
              <div class="space-y-3">
                <div>
                  <div class="insp-label">Background color</div>
                  <div class="flex items-center gap-2">
                    <input
                      aria-label="Background color"
                      type="color"
                      :value="hexFromProp(p.headerBg, '#f9fafb')"
                      class="w-8 h-8 rounded-chip cursor-pointer border border-b-border shrink-0 p-0.5"
                      @input="update('headerBg', ($event.target as HTMLInputElement).value)"
                    />
                    <VTextField
                      aria-label="Background color"
                      :model-value="(p.headerBg as string) ?? ''"
                      density="compact"
                      hide-details
                      placeholder="#f9fafb"
                      @update:model-value="v => update('headerBg', v)"
                    />
                  </div>
                  <button type="button" class="insp-action" @click="update('headerBg', '')">
                    Reset to default
                  </button>
                </div>
                <div>
                  <div class="insp-label">Text color</div>
                  <div class="flex items-center gap-2">
                    <input
                      aria-label="Text color"
                      type="color"
                      :value="hexFromProp(p.headerColor, '#4b5563')"
                      class="w-8 h-8 rounded-chip cursor-pointer border border-b-border shrink-0 p-0.5"
                      @input="update('headerColor', ($event.target as HTMLInputElement).value)"
                    />
                    <VTextField
                      aria-label="Text color"
                      :model-value="(p.headerColor as string) ?? ''"
                      density="compact"
                      hide-details
                      placeholder="#4b5563"
                      @update:model-value="v => update('headerColor', v)"
                    />
                  </div>
                  <button type="button" class="insp-action" @click="update('headerColor', '')">
                    Reset to default
                  </button>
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
