<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
// Who did what, and when (PRD PUB-7). The filters and the page are in the
// address, so Back returns to them and a view can be sent to another admin.
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/composables/useApi'
import AdminLayout from '@/components/admin/AdminLayout.vue'
import { apiErrorMessage } from '@/utils/apiError'
import {
  KINDS,
  actionText,
  actorText,
  detailTexts,
  kindText,
  targetText,
  timeText,
  type AuditEntry,
} from '@/utils/auditLog'
import { allPages, type Page } from '@/utils/paging'

const PER_PAGE = 50

const route = useRoute()
const router = useRouter()

const one = (name: string) => {
  const value = route.query[name]
  return (Array.isArray(value) ? value[0] : value) || null
}
const kind = computed(() => one('kind'))
const person = computed(() => one('person'))
const target = computed(() => one('target'))
const page = computed(() => Math.max(1, Math.floor(Number(one('page'))) || 1))
const filtered = computed(() => !!(kind.value || person.value || target.value))

/** Opens the first page of the list with these filters. */
function show(filters: { kind?: string | null; person?: string | null; target?: string | null }) {
  const query = { kind: kind.value, person: person.value, target: target.value, ...filters }
  return router.push({ query: Object.fromEntries(Object.entries(query).filter(([, v]) => v)) })
}

const entries = ref<AuditEntry[]>([])
const total = ref(0)
const pages = ref(1)
const loading = ref(true)
const error = ref('')
let asked = 0

async function load() {
  const mine = ++asked
  loading.value = true
  error.value = ''
  try {
    const { data } = await api.get<Page<AuditEntry>>('/audit-log', {
      params: {
        page: page.value,
        per_page: PER_PAGE,
        ...(kind.value && { target_type: kind.value }),
        ...(person.value && { actor_id: person.value }),
        ...(target.value && { target_id: target.value }),
      },
    })
    if (mine !== asked) return // another filter was chosen meanwhile
    entries.value = data.data
    total.value = data.meta.total
    pages.value = data.meta.pages
  } catch (err) {
    if (mine !== asked) return
    entries.value = []
    error.value = apiErrorMessage(err) ?? 'The audit log didn’t load.'
  } finally {
    if (mine === asked) loading.value = false
  }
}
watch([kind, person, target, page], load, { immediate: true })

const kinds = Object.entries(KINDS).map(([value, { many }]) => ({ value, title: many }))

interface Person {
  id: string
  full_name: string
  role: string
}
const people = ref<{ value: string; title: string }[]>([])
onMounted(async () => {
  try {
    const all = await allPages<Person>('/users')
    people.value = all
      .filter(p => ['author', 'editor', 'admin'].includes(p.role))
      .map(p => ({ value: p.id, title: p.full_name }))
      .sort((a, b) => a.title.localeCompare(b.title))
  } catch {
    // The list can be read without this filter.
  }
})

const targetName = computed(() => {
  const entry = entries.value.find(e => e.target.id === target.value)
  return entry ? targetText(entry.target) : target.value
})
</script>

<template>
  <AdminLayout>
    <div class="audit min-h-screen flex flex-col min-w-0 bg-b-surface text-b-ink">
      <header
        class="min-h-14 bg-b-card border-b border-b-border flex items-center justify-between gap-4 px-5 md:px-8"
      >
        <h1 class="display text-base font-semibold">Audit log</h1>
        <VBtn
          variant="outlined"
          size="small"
          rounded="brand"
          class="text-none border-b-border"
          prepend-icon="mdi-refresh"
          :disabled="loading"
          @click="load"
          >Refresh</VBtn
        >
      </header>

      <main class="px-5 md:px-8 py-5 space-y-4 min-w-0">
        <div class="flex flex-wrap items-center gap-3">
          <VSelect
            :model-value="kind"
            :items="kinds"
            label="Show"
            placeholder="Everything"
            persistent-placeholder
            clearable
            density="compact"
            variant="outlined"
            hide-details
            class="grow-0 shrink-0 basis-56"
            @update:model-value="show({ kind: $event })"
          />
          <VAutocomplete
            :model-value="person"
            :items="people"
            label="Done by"
            placeholder="Anyone"
            persistent-placeholder
            clearable
            density="compact"
            variant="outlined"
            hide-details
            no-data-text="Nobody by that name"
            class="grow-0 shrink-0 basis-56"
            @update:model-value="show({ person: $event })"
          />
          <VChip
            v-if="target"
            closable
            size="small"
            variant="outlined"
            close-label="Show everything again"
            @click:close="show({ target: null })"
            ><span class="truncate max-w-72">Only {{ targetName }}</span></VChip
          >
          <p v-if="!error" class="ml-auto font-mono text-xs text-b-muted" aria-live="polite">
            {{ loading ? '…' : `${total} ${total === 1 ? 'entry' : 'entries'}` }}
          </p>
        </div>

        <VAlert v-if="error" type="error" variant="tonal" density="compact" rounded="brand">
          {{ error }}
          <template #append>
            <VBtn variant="text" size="small" class="text-none" @click="load">Try again</VBtn>
          </template>
        </VAlert>

        <div
          v-else
          class="relative bg-b-card border border-b-border rounded-brand overflow-hidden"
          :aria-busy="loading"
        >
          <VProgressLinear v-if="loading" indeterminate absolute color="primary" height="2" />

          <div
            v-if="!entries.length"
            class="px-6 py-16 text-center text-sm text-b-muted"
            :class="{ invisible: loading }"
          >
            <template v-if="filtered">
              <p>Nothing matches these filters.</p>
              <VBtn
                variant="text"
                size="small"
                class="text-none mt-2"
                @click="show({ kind: null, person: null, target: null })"
                >Show everything</VBtn
              >
            </template>
            <p v-else>
              Nothing yet. Each review step and each change by an admin will be listed here.
            </p>
          </div>

          <VTable v-else density="comfortable" class="entries" :class="{ 'opacity-60': loading }">
            <thead>
              <tr>
                <th scope="col">When</th>
                <th scope="col">Who</th>
                <th scope="col">Action</th>
                <th scope="col">On</th>
                <th scope="col">Details</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="entry in entries" :key="entry.id">
                <td class="font-mono text-xs text-b-muted whitespace-nowrap">
                  <time :datetime="entry.at">{{ timeText(entry.at) }}</time>
                </td>
                <td>
                  {{ actorText(entry.actor) }}
                  <span v-if="entry.actor.id" class="block text-xs text-b-muted">{{
                    entry.actor.role
                  }}</span>
                </td>
                <td class="font-medium">{{ actionText(entry.action) }}</td>
                <td class="min-w-44">
                  <button
                    type="button"
                    class="text-left underline decoration-b-border underline-offset-4 hover:decoration-current cursor-pointer break-words"
                    :class="{
                      'font-mono text-xs break-all':
                        !entry.target.name && entry.target.type === 'asset',
                    }"
                    :title="`Show only ${targetText(entry.target)}`"
                    @click="show({ target: entry.target.id })"
                  >
                    {{ targetText(entry.target) }}
                  </button>
                  <span
                    v-if="entry.target.name || entry.target.type !== 'settings'"
                    class="block text-xs text-b-muted"
                    >{{ kindText(entry.target.type) }}</span
                  >
                </td>
                <td class="font-mono text-xs text-b-muted">
                  <span v-for="text in detailTexts(entry.details)" :key="text" class="block">{{
                    text
                  }}</span>
                </td>
              </tr>
            </tbody>
          </VTable>
        </div>

        <VPagination
          v-if="!error && pages > 1"
          :model-value="page"
          :length="pages"
          :total-visible="5"
          density="comfortable"
          rounded="brand"
          @update:model-value="
            router.push({ query: { ...route.query, page: $event > 1 ? $event : undefined } })
          "
        />
      </main>
    </div>
  </AdminLayout>
</template>

<style scoped>
.audit :deep(input::placeholder) {
  color: var(--b-subtle);
  opacity: 1;
}
.entries {
  background: transparent;
  color: inherit;
}
.entries :is(th, td) {
  border-color: var(--b-border) !important;
}
.entries th {
  height: 36px !important;
  background: var(--b-surface) !important;
  color: var(--b-muted) !important;
  font-size: 12px;
  font-weight: 500 !important;
}
.entries td {
  padding-block: 8px !important;
  font-size: 13px;
  vertical-align: top;
}
</style>
