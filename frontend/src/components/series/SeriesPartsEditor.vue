<script setup lang="ts">
// The tutorials of a series, in order (PRD SER-6, SER-7, SER-10): add, take
// out and move with buttons, so it all works from the keyboard. Authors are
// offered their own tutorials; editors and admins anyone's. A tutorial in
// another series is listed but can't be added (a tutorial is in one series
// at most).
import { computed, nextTick, ref } from 'vue'
import api from '@/composables/useApi'
import type { AddableTutorial, SeriesItemState } from '@/types/series'

const props = defineProps<{ seriesId: string | null; canAddOthers: boolean }>()
const items = defineModel<SeriesItemState[]>({ required: true })

const STATUS_LABEL: Record<string, string> = {
  draft: 'Draft',
  in_review: 'In review',
  approved: 'Approved',
  published: 'Published',
  archived: 'Archived',
}

const live = ref('') // what a screen reader is told after a move
const listEl = ref<HTMLOListElement | null>(null)
const addListEl = ref<HTMLUListElement | null>(null)
const searchEl = ref<HTMLInputElement | null>(null)

async function focusRow(index: number, action: string) {
  await nextTick()
  // The same button again; at the top or bottom, where it is disabled, the
  // other move button; failing that, the row.
  const other = action === 'up' ? 'down' : action === 'down' ? 'up' : action
  const pick = (a: string) =>
    listEl.value?.querySelectorAll<HTMLButtonElement>(`[data-action="${a}"]`)[index]
  const btn = [pick(action), pick(other)].find(b => b && !b.disabled)
  ;(btn ?? listEl.value?.querySelectorAll<HTMLElement>('[data-row]')[index])?.focus()
}

function move(index: number, by: -1 | 1) {
  const to = index + by
  if (to < 0 || to >= items.value.length) return
  const next = [...items.value]
  const [it] = next.splice(index, 1)
  next.splice(to, 0, it)
  items.value = next
  live.value = `${titleOf(it)} is now part ${to + 1} of ${next.length}`
  focusRow(to, by < 0 ? 'up' : 'down')
}

function remove(index: number) {
  const it = items.value[index]
  // `items` itself has the new list only after the next render
  const left = items.value.filter((_, i) => i !== index)
  items.value = left
  live.value = `${titleOf(it)} taken out of the series`
  if (left.length) focusRow(Math.min(index, left.length - 1), 'remove')
  else searchEl.value?.focus()
}

const titleOf = (it: SeriesItemState) => it.current_title ?? it.title

// What readers get for a part that isn't published (public_parts in tutorial-svc)
function forReaders(it: SeriesItemState): string {
  if (!it.status) return 'take it out before you save'
  if (it.status === 'archived') return 'left out of the series page'
  return it.status === 'published' ? '' : 'readers see “coming soon”'
}

// ── Adding ───────────────────────────────────────────────────────────────────
const query = ref('')
const addable = ref<AddableTutorial[]>([])
const loadingAddable = ref(false)
const addableError = ref(false)
let searchTimer: ReturnType<typeof setTimeout> | undefined

async function loadAddable() {
  loadingAddable.value = true
  addableError.value = false
  try {
    addable.value = (
      await api.get<AddableTutorial[]>('/series/addable-tutorials', { params: { q: query.value } })
    ).data
  } catch {
    addableError.value = true
  } finally {
    loadingAddable.value = false
  }
}

function onQuery() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(loadAddable, 250)
}

const inSeries = computed(() => new Set(items.value.map(i => i.tutorial_id)))
const offered = computed(() => addable.value.filter(t => !inSeries.value.has(t.id)))
const elsewhere = (t: AddableTutorial) => !!t.series_id && t.series_id !== props.seriesId

async function add(t: AddableTutorial) {
  const at = offered.value.indexOf(t)
  const part = items.value.length + 1
  items.value = [
    ...items.value,
    {
      tutorial_id: t.id,
      title: t.title,
      current_title: t.title,
      slug: t.slug,
      status: t.status,
      author_id: t.author_id,
      author_name: t.author_name,
      read_time_minutes: null,
    },
  ]
  live.value = `${t.title} added as part ${part}`
  // The pressed button goes away: on to the next one that can be added, the
  // one before it, or the search
  await nextTick()
  const rows = [...(addListEl.value?.children ?? [])].map(row => row.querySelector('button'))
  const next = [...rows.slice(at), ...rows.slice(0, at).reverse()].find(b => b && !b.disabled)
  ;(next ?? searchEl.value)?.focus()
}

defineExpose({ loadAddable })
</script>

<template>
  <div>
    <p class="sr-only" aria-live="polite">{{ live }}</p>

    <ol
      v-if="items.length"
      ref="listEl"
      class="border border-b-border rounded-brand bg-b-card divide-y divide-b-border"
    >
      <li
        v-for="(it, i) in items"
        :key="it.tutorial_id"
        data-row
        tabindex="-1"
        class="flex items-center gap-3 px-3 py-2.5 sm:px-4 focus:outline-none"
      >
        <span class="font-mono text-[11px] text-b-muted w-6 shrink-0" aria-hidden="true">{{
          String(i + 1).padStart(2, '0')
        }}</span>
        <div class="flex-1 min-w-0">
          <p class="text-[14px] font-semibold text-b-ink leading-snug truncate">
            <span class="sr-only">Part {{ i + 1 }}: </span>{{ titleOf(it) }}
          </p>
          <p class="font-mono text-[11px] text-b-muted flex flex-wrap gap-x-2">
            <span>{{ it.status ? (STATUS_LABEL[it.status] ?? it.status) : 'Deleted' }}</span>
            <span v-if="it.author_name">· {{ it.author_name }}</span>
            <span v-if="forReaders(it)">· {{ forReaders(it) }}</span>
          </p>
        </div>
        <div class="flex items-center gap-1 shrink-0">
          <button
            type="button"
            data-action="up"
            class="icon-btn"
            :disabled="i === 0"
            :aria-label="`Move ${titleOf(it)} up`"
            @click="move(i, -1)"
          >
            <AppIcon icon="arrow_upward" class="text-[16px]" />
          </button>
          <button
            type="button"
            data-action="down"
            class="icon-btn"
            :disabled="i === items.length - 1"
            :aria-label="`Move ${titleOf(it)} down`"
            @click="move(i, 1)"
          >
            <AppIcon icon="arrow_downward" class="text-[16px]" />
          </button>
          <button
            type="button"
            data-action="remove"
            class="icon-btn"
            :aria-label="`Take ${titleOf(it)} out of the series`"
            @click="remove(i)"
          >
            <AppIcon icon="close" class="text-[16px]" />
          </button>
        </div>
      </li>
    </ol>
    <p
      v-else
      class="text-[13.5px] text-b-muted border border-dashed border-b-border2 rounded-brand px-4 py-5"
    >
      No tutorials yet. Add them below, drafts included.
    </p>

    <div class="mt-5">
      <label for="series-add-search" class="block text-[13px] font-semibold text-b-ink mb-1"
        >Add a tutorial</label
      >
      <p id="series-add-hint" class="text-[12px] text-b-muted mb-2">
        {{
          canAddOthers
            ? 'Any tutorial that isn’t in another series.'
            : 'Your own tutorials that aren’t in another series. An editor can add another author’s.'
        }}
      </p>
      <input
        id="series-add-search"
        ref="searchEl"
        v-model="query"
        type="search"
        maxlength="100"
        autocomplete="off"
        aria-describedby="series-add-hint"
        placeholder="Search by title"
        class="field w-full"
        @input="onQuery"
        @focus="!addable.length && !loadingAddable && loadAddable()"
      />
      <p v-if="addableError" role="alert" class="text-[13px] text-b-ink2 mt-2">
        The tutorials couldn’t be loaded.
        <button type="button" class="underline" @click="loadAddable">Try again</button>
      </p>
      <ul
        v-else-if="offered.length"
        ref="addListEl"
        class="mt-2 max-h-72 overflow-y-auto border border-b-border rounded-brand bg-b-card divide-y divide-b-border"
        aria-label="Tutorials you can add"
      >
        <li v-for="t in offered" :key="t.id" class="flex items-center gap-3 px-3 py-2">
          <div class="flex-1 min-w-0">
            <p class="text-[13.5px] text-b-ink truncate">{{ t.title }}</p>
            <p class="font-mono text-[11px] text-b-muted">
              {{ STATUS_LABEL[t.status] ?? t.status
              }}<template v-if="t.author_name"> · {{ t.author_name }}</template
              ><template v-if="elsewhere(t)"> · in another series</template>
            </p>
          </div>
          <button
            type="button"
            class="btn-secondary h-8 px-3 text-[12.5px]"
            :disabled="elsewhere(t)"
            :aria-label="`Add ${t.title}`"
            @click="add(t)"
          >
            Add
          </button>
        </li>
      </ul>
      <p
        v-else-if="!loadingAddable && (query || addable.length)"
        class="text-[13px] text-b-muted mt-2"
      >
        No other tutorials match.
      </p>
    </div>
  </div>
</template>

<style scoped>
.icon-btn {
  width: 32px;
  height: 32px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--brand-radius);
  color: var(--b-ink-2);
  border: 1px solid transparent;
}
.icon-btn:hover:not(:disabled) {
  background: var(--b-surface);
  border-color: var(--b-border);
}
.icon-btn:disabled {
  color: var(--b-faint);
  cursor: not-allowed;
}
.icon-btn:focus-visible,
.btn-secondary:focus-visible,
.field:focus-visible {
  outline: 2px solid var(--b-ink);
  outline-offset: 2px;
}
.field {
  height: 40px;
  padding: 0 12px;
  border: 1px solid var(--b-border-2);
  border-radius: var(--brand-radius);
  background: var(--b-card);
  color: var(--b-ink);
  font-size: 14px;
}
.btn-secondary {
  border: 1px solid var(--b-border-2);
  border-radius: var(--brand-radius);
  background: var(--b-card);
  color: var(--b-ink);
  font-weight: 600;
}
.btn-secondary:hover:not(:disabled) {
  background: var(--b-surface);
}
.btn-secondary:disabled {
  color: var(--b-muted);
  border-color: var(--b-border);
  cursor: not-allowed;
}
li[data-row]:focus-visible {
  outline: 2px solid var(--b-ink);
  outline-offset: -2px;
}
</style>
