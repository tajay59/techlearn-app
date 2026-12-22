<script setup lang="ts">
import { computed, onMounted, ref, type CSSProperties } from 'vue'
// Cells are sanitised, and escaped if sanitising isn't possible (Security model TH-13).
import { renderInlineMarkdown } from '@/utils/markdown'
import type { AnyBlock } from '@/types/tutorial'
import { useThemeColour } from '@/composables/useThemeColour'
import { readableOn, textOn } from '@/utils/cssColour'
import type { ComparisonColumn, ComparisonRow, ComparisonCell } from '@/types/blocks'

const props = defineProps<{ block: AnyBlock }>()

const p = computed(() => props.block.props as Record<string, any>)
const colour = useThemeColour()

// A tonal badge's text sits on a wash of its own colour: Vuetify's
// --v-activated-opacity, 12%, or 8% inside .tutorial-canvas (assets/main.css).
// Read where the table is; 12%, the harder case, until then.
const root = ref<HTMLElement>()
const tonal = ref(0.12)
onMounted(() => {
  const value = root.value && parseFloat(getComputedStyle(root.value).getPropertyValue('--v-activated-opacity'))
  if (value && value > 0 && value <= 1) tonal.value = value
})

const columns  = computed<ComparisonColumn[]>(() => p.value.columns ?? [])
const rows     = computed<ComparisonRow[]>(() => p.value.rows ?? [])

const showHighlight    = computed(() => p.value.show_highlight !== false)
const bestColor        = computed(() => p.value.highlight_best_color  || '#dcfce7')
const worstColor       = computed(() => p.value.highlight_worst_color || '#fee2e2')
const stickyLabelCol   = computed(() => p.value.sticky_label_col !== false)
const striped          = computed(() => !!p.value.striped)
const showUnits        = computed(() => p.value.show_units !== false)
const headerBg         = computed(() => p.value.header_bg  || '#f9fafb')
const headerColor      = computed(() => p.value.header_color || '#374151')

/**
 * A badge's colour, if its text reads on the wash of itself over the header;
 * else ink or white, whichever reads on the header.
 */
function badgeColour(name: string | undefined): string {
  const c = colour(name)
  if (c && readableOn(c, headerBg.value, tonal.value) === c) return c
  return textOn(headerBg.value, 'var(--b-card)')
}

function cellAt(row: ComparisonRow, ci: number): ComparisonCell {
  return row.cells?.[ci] ?? { value: '' }
}

function cellBg(cell: ComparisonCell): string {
  if (!showHighlight.value || !cell.highlight) return ''
  return cell.highlight === 'best' ? bestColor.value : worstColor.value
}



const labelThStyle = computed((): CSSProperties => ({
  position: stickyLabelCol.value ? 'sticky' : 'static',
  left: '0',
  zIndex: stickyLabelCol.value ? '2' : 'auto',
  backgroundColor: headerBg.value,
  color: headerColor.value,
  minWidth: '140px',
  padding: '10px 14px',
  borderBottom: '2px solid #e5e7eb',
  textAlign: 'left' as const,
  fontSize: '11px',
  fontWeight: '600',
  textTransform: 'uppercase' as const,
  letterSpacing: '0.04em',
  whiteSpace: 'nowrap' as const,
}))

const colThStyle = computed(() => (_col: ComparisonColumn) => ({
  backgroundColor: headerBg.value,
  color: headerColor.value,
  minWidth: '140px',
  borderBottom: '2px solid #e5e7eb',
  textAlign: 'center' as const,
  verticalAlign: 'bottom' as const,
  padding: '0',
}))

const labelTdStyle = computed(() => (ri: number): CSSProperties => ({
  position: stickyLabelCol.value ? 'sticky' : 'static',
  left: '0',
  zIndex: stickyLabelCol.value ? '1' : 'auto',
  backgroundColor: striped.value && ri % 2 === 1 ? '#f9fafb' : '#ffffff',
  padding: '10px 14px',
  borderBottom: '1px solid #f3f4f6',
  fontWeight: '500',
  color: '#374151',
  fontSize: '13px',
  whiteSpace: 'nowrap' as const,
}))
</script>

<template>
  <div ref="root" class="w-full">

    <!-- Empty state -->
    <div
      v-if="columns.length === 0"
      class="flex flex-col items-center justify-center gap-2 bg-gray-50 rounded-xl py-10"
    >
      <AppIcon icon="table_view" class="text-4xl text-gray-300" />
      <span class="text-xs text-gray-600">No columns configured</span>
    </div>

    <template v-else>
      <!-- Title -->
      <p v-if="p.title" class="text-base font-semibold text-gray-800 mb-3">{{ p.title }}</p>

      <!-- Scrollable table wrapper -->
      <div class="overflow-x-auto rounded-xl border border-gray-200">
        <table class="w-full border-collapse" style="min-width: 100%;">

          <thead>
            <tr>
              <!-- Empty label-column header -->
              <th :style="labelThStyle" />

              <!-- Column headers -->
              <th
                v-for="col in columns"
                :key="col.id"
                :style="colThStyle(col)"
              >
                <!-- Full-width banner image -->
                <div
                  v-if="col.image_asset_id"
                  class="w-full overflow-hidden"
                  style="height: 80px;"
                >
                  <img
                    :src="`/media/${col.image_asset_id}`"
                    :alt="col.label"
                    style="width: 100%; height: 80px; object-fit: cover; display: block;"
                  />
                </div>

                <!-- Label + subtitle + badge -->
                <div class="px-4 py-2.5 flex flex-col items-center gap-1">
                  <span class="text-[13px] font-semibold leading-tight" :style="{ color: headerColor }">{{ col.label }}</span>
                  <span v-if="col.subtitle" class="text-[11px] leading-tight" style="color: #9ca3af;">{{ col.subtitle }}</span>
                  <VChip
                    v-if="col.badge"
                    :color="badgeColour(col.badge_color)"
                    size="x-small"
                    variant="tonal"
                    class="mt-0.5"
                  >{{ col.badge }}</VChip>
                </div>
              </th>
            </tr>
          </thead>

          <tbody>
            <tr
              v-for="(row, ri) in rows"
              :key="row.id"
              :class="striped && ri % 2 === 1 ? 'bg-gray-50' : 'bg-white'"
            >
              <!-- Row label -->
              <td :style="labelTdStyle(ri)">
                {{ row.label }}
                <span
                  v-if="showUnits && row.unit"
                  class="text-[11px] text-gray-600 ml-1"
                >{{ row.unit }}</span>
              </td>

              <!-- Data cells -->
              <td
                v-for="(col, ci) in columns"
                :key="col.id"
                class="text-center text-[13px] text-gray-700"
                style="padding: 10px 14px; border-bottom: 1px solid #f3f4f6; vertical-align: middle;"
                :style="{ backgroundColor: cellBg(cellAt(row, ci)) || undefined }"
              >
                <span
                  v-html="renderInlineMarkdown(cellAt(row, ci).value)"
                  class="leading-snug"
                />
                <template v-if="showHighlight && cellAt(row, ci).highlight">
                  <span
                    v-if="cellAt(row, ci).highlight === 'best'"
                    class="ml-1 text-[11px] font-semibold text-green-600"
                  >↑</span>
                  <span
                    v-else
                    class="ml-1 text-[11px] font-semibold text-red-500"
                  >↓</span>
                </template>
              </td>
            </tr>

            <!-- No rows state -->
            <tr v-if="rows.length === 0">
              <td
                :colspan="columns.length + 1"
                class="text-center text-xs text-gray-600 italic py-8"
              >No data</td>
            </tr>
          </tbody>

        </table>
      </div>
    </template>
  </div>
</template>
