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
import DataTable from '@/components/admin/DataTable.vue'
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

const columns = [
  { key: 'at', label: 'When' },
  { key: 'who', label: 'Who' },
  { key: 'action', label: 'Action' },
  { key: 'on', label: 'On', class: 'sm:min-w-44' },
  { key: 'details', label: 'Details' },
]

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
  <AdminLayout title="Audit log">
    <template #actions>
      <button type="button" class="btn" :disabled="loading" @click="load">
        <AppIcon icon="refresh-outline" size="16" />Refresh
      </button>
    </template>

    <div class="min-w-0 space-y-4">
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
          <button type="button" class="btn btn-sm" @click="load">Try again</button>
        </template>
      </VAlert>

      <DataTable
        v-else
        label="Audit log"
        :columns="columns"
        :rows="entries"
        row-key="id"
        :loading="loading"
      >
        <template #empty>
          <template v-if="filtered">
            <p>Nothing matches these filters.</p>
            <button
              type="button"
              class="link mt-3"
              @click="show({ kind: null, person: null, target: null })"
            >
              Show everything
            </button>
          </template>
          <p v-else>
            Nothing yet. Each review step and each change by an admin will be listed here.
          </p>
        </template>
        <template #cell-at="{ row }">
          <time :datetime="row.at" class="whitespace-nowrap font-mono text-[12px] text-b-muted">{{
            timeText(row.at)
          }}</time>
        </template>
        <template #cell-who="{ row }">
          {{ actorText(row.actor) }}
          <span v-if="row.actor.id" class="text-[13px] text-b-muted sm:block">{{
            row.actor.role
          }}</span>
        </template>
        <template #cell-action="{ row }">
          <span class="font-medium">{{ actionText(row.action) }}</span>
        </template>
        <template #cell-on="{ row }">
          <button
            type="button"
            class="cursor-pointer break-words text-left underline decoration-b-border2 underline-offset-4 hover:decoration-current"
            :class="{
              'font-mono text-xs break-all': !row.target.name && row.target.type === 'asset',
            }"
            :title="`Show only ${targetText(row.target)}`"
            @click="show({ target: row.target.id })"
          >
            {{ targetText(row.target) }}
          </button>
          <span
            v-if="row.target.name || row.target.type !== 'settings'"
            class="block text-[13px] text-b-muted"
            >{{ kindText(row.target.type) }}</span
          >
        </template>
        <template #cell-details="{ row }">
          <span
            v-for="text in detailTexts(row.details)"
            :key="text"
            class="block font-mono text-xs text-b-muted"
            >{{ text }}</span
          >
        </template>
      </DataTable>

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
    </div>
  </AdminLayout>
</template>
