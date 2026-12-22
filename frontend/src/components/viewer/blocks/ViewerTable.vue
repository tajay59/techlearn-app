<script setup lang="ts">
import { ref, computed, watch } from 'vue'
// Cells are sanitised, and escaped if sanitising isn't possible (Security model TH-13).
import { renderInlineMarkdown } from '@/utils/markdown'

interface TableColumn {
  key: string
  label: string
  width?: string
  align?: 'left' | 'center' | 'right'
  sortable?: boolean
}

interface SortSpec {
  key: string
  dir: 'asc' | 'desc'
}

const props = defineProps<{
  columns?: TableColumn[]
  rows?: Record<string, unknown>[]
  caption?: string
  sortable?: boolean
  striped?: boolean
  bordered?: boolean
  compact?: boolean
  headerBg?: string
  headerColor?: string
  fixedHeader?: boolean
  tableHeight?: string
  multiSort?: boolean
  searchable?: boolean
  itemsPerPage?: number
  bgOverride?: string
  wrapperPadding?: string
  wrapperPaddingTop?: string
  wrapperPaddingRight?: string
  wrapperPaddingBottom?: string
  wrapperPaddingLeft?: string
  wrapperMargin?: string
  wrapperMarginTop?: string
  wrapperMarginRight?: string
  wrapperMarginBottom?: string
  wrapperMarginLeft?: string
  borderWidth?: string
  borderStyle?: string
  borderColor?: string
  borderRadius?: string
}>()

// ── Sort ───────────────────────────────────────────────────────────────────────

const sortSpecs = ref<SortSpec[]>([])
const currentPage = ref(1)

function isSortable(col: TableColumn) {
  return col.sortable ?? props.sortable ?? false
}

function getSortSpec(key: string): SortSpec | null {
  return sortSpecs.value.find(s => s.key === key) ?? null
}

function getSortPriority(key: string): number | null {
  const idx = sortSpecs.value.findIndex(s => s.key === key)
  return idx >= 0 ? idx + 1 : null
}

function toggleSort(col: TableColumn) {
  if (!isSortable(col)) return
  currentPage.value = 1

  if (props.multiSort) {
    const idx = sortSpecs.value.findIndex(s => s.key === col.key)
    if (idx < 0) {
      sortSpecs.value = [...sortSpecs.value, { key: col.key, dir: 'asc' }]
    } else if (sortSpecs.value[idx].dir === 'asc') {
      const specs = [...sortSpecs.value]
      specs[idx] = { key: col.key, dir: 'desc' }
      sortSpecs.value = specs
    } else {
      sortSpecs.value = sortSpecs.value.filter((_, i) => i !== idx)
    }
  } else {
    const existing = sortSpecs.value.find(s => s.key === col.key)
    if (!existing) {
      sortSpecs.value = [{ key: col.key, dir: 'asc' }]
    } else if (existing.dir === 'asc') {
      sortSpecs.value = [{ key: col.key, dir: 'desc' }]
    } else {
      sortSpecs.value = []
    }
  }
}

// ── Search ─────────────────────────────────────────────────────────────────────

const searchQuery = ref('')

watch([searchQuery, () => props.rows], () => {
  currentPage.value = 1
})

const filteredRows = computed(() => {
  const base = props.rows ?? []
  if (!props.searchable || !searchQuery.value.trim()) return base
  const q = searchQuery.value.toLowerCase()
  return base.filter(row =>
    Object.values(row).some(val =>
      String(val ?? '')
        .toLowerCase()
        .includes(q),
    ),
  )
})

// ── Sort pipeline ──────────────────────────────────────────────────────────────

const sortedRows = computed(() => {
  const base = filteredRows.value
  if (sortSpecs.value.length === 0) return base
  return [...base].sort((a, b) => {
    for (const spec of sortSpecs.value) {
      const av = String(a[spec.key] ?? '')
      const bv = String(b[spec.key] ?? '')
      const cmp = av.localeCompare(bv, undefined, { numeric: true, sensitivity: 'base' })
      if (cmp !== 0) return spec.dir === 'asc' ? cmp : -cmp
    }
    return 0
  })
})

// ── Pagination ─────────────────────────────────────────────────────────────────

const pageSize = computed(() => Number(props.itemsPerPage) || 0)

const totalPages = computed(() =>
  pageSize.value > 0 ? Math.max(1, Math.ceil(sortedRows.value.length / pageSize.value)) : 1,
)

const pagedRows = computed(() => {
  if (pageSize.value <= 0) return sortedRows.value
  const start = (currentPage.value - 1) * pageSize.value
  return sortedRows.value.slice(start, start + pageSize.value)
})

const rangeStart = computed(() =>
  sortedRows.value.length === 0 ? 0 : (currentPage.value - 1) * pageSize.value + 1,
)
const rangeEnd = computed(() =>
  Math.min(currentPage.value * pageSize.value, sortedRows.value.length),
)

// ── Markdown ───────────────────────────────────────────────────────────────────

// ── Styles ─────────────────────────────────────────────────────────────────────

const outerStyle = computed(() => {
  const s: Record<string, string> = {}
  if (props.wrapperMarginTop) s.marginTop = props.wrapperMarginTop
  if (props.wrapperMarginRight) s.marginRight = props.wrapperMarginRight
  if (props.wrapperMarginBottom) s.marginBottom = props.wrapperMarginBottom
  if (props.wrapperMarginLeft) s.marginLeft = props.wrapperMarginLeft
  if (props.wrapperMargin && !Object.keys(s).length) s.margin = props.wrapperMargin
  return s
})

const shellStyle = computed(() => {
  const s: Record<string, string> = {}
  if (props.bgOverride) s.backgroundColor = props.bgOverride
  if (props.borderWidth) {
    s.borderWidth = props.borderWidth
    s.borderStyle = props.borderStyle || 'solid'
    if (props.borderColor) s.borderColor = props.borderColor
  }
  if (props.borderRadius) s.borderRadius = props.borderRadius
  if (props.wrapperPaddingTop) s.paddingTop = props.wrapperPaddingTop
  if (props.wrapperPaddingRight) s.paddingRight = props.wrapperPaddingRight
  if (props.wrapperPaddingBottom) s.paddingBottom = props.wrapperPaddingBottom
  if (props.wrapperPaddingLeft) s.paddingLeft = props.wrapperPaddingLeft
  if (props.wrapperPadding && !s.paddingTop) s.padding = props.wrapperPadding
  return s
})

const headerCellStyle = computed(() => {
  const s: Record<string, string> = {}
  if (props.headerBg) s.backgroundColor = props.headerBg
  if (props.headerColor) s.color = props.headerColor
  return s
})

const tableContainerStyle = computed(() => {
  const s: Record<string, string> = { overflowX: 'auto' }
  if (props.fixedHeader && props.tableHeight) {
    s.maxHeight = props.tableHeight
    s.overflowY = 'auto'
  }
  return s
})

const cellPad = computed(() => (props.compact ? '5px 10px' : '10px 16px'))
const headPad = computed(() => (props.compact ? '6px 10px' : '10px 16px'))

const resolvedColumns = computed(() => props.columns ?? [])
const hasBorderWrapper = computed(() => !!(props.borderWidth || shellStyle.value.borderWidth))
</script>

<template>
  <div :style="outerStyle">
    <div :style="shellStyle">
      <!-- Empty state -->
      <div
        v-if="resolvedColumns.length === 0"
        class="flex flex-col items-center justify-center gap-2 bg-gray-50 rounded-xl py-10"
      >
        <AppIcon icon="table_chart" class="text-4xl text-gray-300" />
        <span class="text-xs text-gray-600">No columns configured</span>
      </div>

      <template v-else>
        <!-- Search bar -->
        <div v-if="searchable" class="mb-3 relative">
          <AppIcon
            icon="search"
            size="18"
            class="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none"
          />
          <input
            v-model="searchQuery"
            type="text"
            class="w-full pl-9 pr-3 py-2 text-sm border border-gray-200 rounded-xl outline-none bg-white transition-colors"
            style="focus: border-blue-400"
            placeholder="Search…"
          />
        </div>

        <!-- Table -->
        <div
          :style="tableContainerStyle"
          class="rounded-xl"
          :class="{ 'border border-gray-200': !hasBorderWrapper }"
        >
          <table class="w-full text-sm border-collapse" style="min-width: 100%">
            <caption
              v-if="caption"
              class="text-xs text-gray-500 italic pb-2 text-left px-1 caption-top"
            >
              {{
                caption
              }}
            </caption>

            <thead :class="{ 'sticky top-0 z-10': fixedHeader }">
              <tr>
                <th
                  v-for="col in resolvedColumns"
                  :key="col.key"
                  :style="{
                    ...headerCellStyle,
                    textAlign: col.align ?? 'left',
                    width: col.width || undefined,
                    padding: headPad,
                    ...(bordered
                      ? { border: '1px solid #e5e7eb' }
                      : { borderBottom: '2px solid #e5e7eb' }),
                  }"
                  class="text-xs font-semibold uppercase tracking-wide text-balance select-none"
                  :class="[
                    !headerBg ? 'bg-gray-50' : '',
                    !headerColor ? 'text-gray-600' : '',
                    isSortable(col) ? 'cursor-pointer transition-all hover:brightness-95' : '',
                  ]"
                  @click="toggleSort(col)"
                >
                  <span class="inline-flex items-center gap-1">
                    {{ col.label }}

                    <!-- Sort indicators -->
                    <template v-if="isSortable(col)">
                      <span
                        v-if="getSortSpec(col.key)"
                        class="inline-flex items-center gap-0.5 text-blue-500"
                      >
                        <AppIcon
                          :icon="
                            getSortSpec(col.key)!.dir === 'asc' ? 'arrow_upward' : 'arrow_downward'
                          "
                          size="13"
                        />
                        <span
                          v-if="multiSort && sortSpecs.length > 1"
                          class="text-[11px] font-bold leading-none"
                          >{{ getSortPriority(col.key) }}</span
                        >
                      </span>
                      <AppIcon icon="unfold_more" size="13" class="text-gray-300" v-else />
                    </template>
                  </span>
                </th>
              </tr>
            </thead>

            <tbody class="divide-y divide-gray-100">
              <tr
                v-for="(row, ri) in pagedRows"
                :key="ri"
                class="transition-colors"
                :class="striped && ri % 2 === 1 ? 'bg-gray-50/60' : 'hover:bg-gray-50/40'"
              >
                <td
                  v-for="col in resolvedColumns"
                  :key="col.key"
                  :style="{
                    textAlign: col.align ?? 'left',
                    padding: cellPad,
                    ...(bordered ? { border: '1px solid #e5e7eb' } : {}),
                  }"
                  class="text-gray-700"
                  v-html="renderInlineMarkdown(String(row[col.key] ?? ''))"
                />
              </tr>

              <!-- Empty / no-results state -->
              <tr v-if="pagedRows.length === 0">
                <td
                  :colspan="resolvedColumns.length"
                  class="text-center text-xs text-gray-600 italic py-8"
                >
                  {{ searchQuery ? 'No matching rows' : 'No data' }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Pagination footer -->
        <div
          v-if="pageSize > 0 && (totalPages > 1 || sortedRows.length > 0)"
          class="flex items-center justify-between mt-2 px-1"
        >
          <span class="text-xs text-gray-600">
            {{
              sortedRows.length === 0
                ? '0 rows'
                : `${rangeStart}–${rangeEnd} of ${sortedRows.length}`
            }}
          </span>
          <div v-if="totalPages > 1" class="flex items-center gap-0.5">
            <button
              class="w-7 h-7 rounded-lg flex items-center justify-center text-gray-500 hover:bg-gray-100 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
              :disabled="currentPage <= 1"
              @click="currentPage--"
            >
              <AppIcon icon="chevron_left" size="16" />
            </button>
            <span class="text-xs text-gray-600 px-2 min-w-14 text-center">
              {{ currentPage }} / {{ totalPages }}
            </span>
            <button
              class="w-7 h-7 rounded-lg flex items-center justify-center text-gray-500 hover:bg-gray-100 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
              :disabled="currentPage >= totalPages"
              @click="currentPage++"
            >
              <AppIcon icon="chevron_right" size="16" />
            </button>
          </div>
        </div>
      </template>
    </div>
  </div>
</template>
