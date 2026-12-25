<script setup lang="ts" generic="T extends object">
// A table of data (design brief 6): mono column names, and on a phone each row
// becomes a block, as five columns don't fit in 390 px. The roles are written
// out because some browsers forget them when a table is laid out as blocks.
export interface Column {
  key: string
  label: string
  /** Classes for every cell of the column, its name included. */
  class?: string
  /** Left out below 600 px. */
  wide?: boolean
  /** The name is only for screen readers: a column of buttons. */
  quiet?: boolean
}

const props = defineProps<{
  label: string
  columns: Column[]
  rows: T[]
  rowKey: keyof T & string
  loading?: boolean
}>()
defineSlots<
  { empty(): unknown } & { [K in `head-${string}`]: () => unknown } & {
    [K in `cell-${string}`]: (scope: { row: T }) => unknown
  }
>()

const keyOf = (row: T) => row[props.rowKey] as PropertyKey
const text = (row: T, key: string) => (row as Record<string, unknown>)[key]
</script>

<template>
  <div class="panel overflow-hidden" :aria-busy="loading || undefined">
    <div v-if="loading && !rows.length">
      <p class="sr-only" role="status">Loading…</p>
      <div
        v-for="n in 5"
        :key="n"
        class="flex items-center gap-6 border-b border-b-border px-4 py-4 last:border-0"
      >
        <span class="skeleton h-3.5 w-2/5" /><span class="skeleton h-3.5 w-1/6" />
        <span class="skeleton ml-auto h-3.5 w-16" />
      </div>
    </div>
    <div v-else-if="!rows.length" class="px-6 py-14 text-center text-[14px] text-b-muted">
      <slot name="empty" />
    </div>
    <div v-else class="overflow-x-auto" :class="loading && 'opacity-60'">
      <table class="data-table" role="table" :aria-label="label">
        <thead role="rowgroup">
          <tr role="row">
            <th v-for="c in columns" :key="c.key" role="columnheader" scope="col" :class="c.class">
              <slot :name="`head-${c.key}`"
                ><span :class="c.quiet && 'sr-only'">{{ c.label }}</span></slot
              >
            </th>
          </tr>
        </thead>
        <tbody role="rowgroup">
          <tr v-for="row in rows" :key="keyOf(row)" role="row">
            <td
              v-for="c in columns"
              :key="c.key"
              role="cell"
              :class="[c.class, c.wide && 'max-sm:!hidden']"
            >
              <slot :name="`cell-${c.key}`" :row="row">{{ text(row, c.key) }}</slot>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<style scoped>
@media (max-width: 599.98px) {
  table,
  tbody,
  td {
    display: block;
  }
  /* The first cell on a line of its own, the short ones beside each other. */
  tr {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    column-gap: 12px;
  }
  thead {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }
  tr {
    padding: 12px 16px;
  }
  tbody tr + tr {
    border-top: 1px solid var(--b-border);
  }
  .data-table td {
    width: auto;
    max-width: none;
    padding: 3px 0;
    border: 0;
    background: none;
    text-align: left;
  }
  .data-table td:first-child,
  .data-table td:first-child[class*='hidden'] + td {
    flex: 1 0 100%;
    min-width: 0;
    max-width: 100%;
  }
  /* A tick box and what it picks share a line. */
  .data-table td.pick-cell {
    flex: none;
  }
  .data-table td.pick-cell + td {
    flex: 1 0 calc(100% - 32px);
    min-width: 0;
    max-width: calc(100% - 32px);
  }
  .data-table td:last-child:not(:first-child) {
    margin-left: auto;
  }
}
</style>
