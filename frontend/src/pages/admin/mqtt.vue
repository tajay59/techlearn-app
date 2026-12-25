<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import api from '@/composables/useApi'
import { useConfirm } from '@/composables/useConfirm'
import { useToast } from '@/composables/useToast'
import AdminDialog from '@/components/admin/AdminDialog.vue'
import AdminLayout from '@/components/admin/AdminLayout.vue'
import DataTable from '@/components/admin/DataTable.vue'
import StatRow from '@/components/admin/StatRow.vue'
import StatusDot from '@/components/shared/StatusDot.vue'
import { apiErrorMessage } from '@/utils/apiError'

// ── Types ──────────────────────────────────────────────────────────────────────

interface InternalStats {
  status?: 'closed' | 'open'
  message?: string
  active_clients: number
  topic_count: number
  throughput_pm: number
  drop_rate: number
  uptime_secs: number | null
  broker_version: string | null
  sparkline: number[]
  healthy: boolean
  uptime_pct: number | null
}

interface BridgeState {
  id: string
  name: string
  url: string
  bridge_enabled: boolean
  active: boolean
  state: 'connected' | 'reconnecting' | 'disconnected' | 'invalid_url' | 'refused_address' | 'idle'
  tls_version: string | null
  topics: number
  throughput_pm: number
}

interface TopicRow {
  topic: string
  count: number
}

interface PayloadMsg {
  broker_id: string
  topic: string
  value: string
  ts: string
}

// ── State ─────────────────────────────────────────────────────────────────────

const internalStats = ref<InternalStats | null>(null)
const bridges = ref<BridgeState[]>([])
const topics = ref<TopicRow[]>([])
const payloadTail = ref<PayloadMsg[]>([])
const selectedTopic = ref<string | null>(null)
const loading = ref(true)

const showModal = ref(false)
const editingId = ref<string | null>(null)
const saving = ref(false)
const testing = ref<string | null>(null)
const testResult = ref<{ status: string; message: string } | null>(null)
const toast = useToast()
const confirm = useConfirm()

const form = ref({
  name: '',
  url: 'mqtt://host:1883',
  username: '',
  password: '',
  qos_default: 1,
  reconnect_delay_ms: 3000,
  bridge_enabled: false,
  active: true,
})

let pollTimer: ReturnType<typeof setInterval> | null = null

// ── Helpers ───────────────────────────────────────────────────────────────────

function showToast(msg: string, type: 'ok' | 'err') {
  toast.add({ severity: type === 'ok' ? 'success' : 'error', summary: msg, life: 3500 })
}

function fmtUptime(secs: number): string {
  if (secs < 60) return `${secs}s`
  if (secs < 3600) return `${Math.floor(secs / 60)}m`
  const h = Math.floor(secs / 3600)
  const m = Math.floor((secs % 3600) / 60)
  return m ? `${h}h ${m}m` : `${h}h`
}

function fmtTs(iso: string): string {
  try {
    const d = new Date(iso)
    return d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
  } catch {
    return iso
  }
}

const filteredTail = computed(() =>
  selectedTopic.value
    ? payloadTail.value.filter(m => m.topic === selectedTopic.value)
    : payloadTail.value,
)

// ── Data fetching ─────────────────────────────────────────────────────────────

async function fetchAll() {
  try {
    const [statsRes, bridgesRes, topicsRes, tailRes] = await Promise.all([
      api.get('/mqtt/brokers/internal/stats'),
      api.get('/mqtt/brokers/bridges/state'),
      api.get('/mqtt/brokers/topics'),
      api.get('/mqtt/brokers/payload-tail?limit=50'),
    ])
    internalStats.value = statsRes.data
    bridges.value = Array.isArray(bridgesRes.data) ? bridgesRes.data : []
    topics.value = Array.isArray(topicsRes.data) ? topicsRes.data : []
    payloadTail.value = Array.isArray(tailRes.data) ? tailRes.data : []
  } catch {
    // silent — keep stale data
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  await fetchAll()
  pollTimer = setInterval(fetchAll, 5000)
})

onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
})

// ── Bridge CRUD ───────────────────────────────────────────────────────────────

function openCreate() {
  editingId.value = null
  testResult.value = null
  form.value = {
    name: '',
    url: 'mqtt://host:1883',
    username: '',
    password: '',
    qos_default: 1,
    reconnect_delay_ms: 3000,
    bridge_enabled: false,
    active: true,
  }
  showModal.value = true
}

function openEdit(b: BridgeState) {
  editingId.value = b.id
  testResult.value = null
  form.value = {
    name: b.name,
    url: b.url,
    username: '',
    password: '',
    qos_default: 1,
    reconnect_delay_ms: 3000,
    bridge_enabled: b.bridge_enabled,
    active: b.active,
  }
  showModal.value = true
}

async function saveBroker() {
  saving.value = true
  try {
    const payload: Record<string, any> = {
      name: form.value.name,
      url: form.value.url,
      username: form.value.username || null,
      qos_default: form.value.qos_default,
      reconnect_delay_ms: form.value.reconnect_delay_ms,
      bridge_enabled: form.value.bridge_enabled,
      active: form.value.active,
      type: 'external',
    }
    if (form.value.password) payload.password = form.value.password

    if (editingId.value) {
      await api.put(`/mqtt/brokers/${editingId.value}`, payload)
      showToast('Bridge updated', 'ok')
    } else {
      await api.post('/mqtt/brokers', payload)
      showToast('Bridge added', 'ok')
    }
    showModal.value = false
    await fetchAll()
  } catch (err: any) {
    showToast(apiErrorMessage(err) ?? 'Save failed', 'err')
  } finally {
    saving.value = false
  }
}

async function testBroker() {
  if (!editingId.value) return
  testing.value = editingId.value
  testResult.value = null
  try {
    const res = await api.post(`/mqtt/brokers/${editingId.value}/test`)
    testResult.value = res.data
  } catch {
    testResult.value = { status: 'error', message: 'Request failed' }
  } finally {
    testing.value = null
  }
}

async function deleteBroker(id: string) {
  const yes = await confirm({
    title: 'Remove bridge?',
    message:
      'This will permanently remove the bridge configuration. The subscriber task will stop within 30 seconds.',
    accept: 'Remove',
    danger: true,
  })
  if (!yes) return
  try {
    await api.delete(`/mqtt/brokers/${id}`)
    showToast('Bridge removed', 'ok')
    await fetchAll()
  } catch (err: any) {
    showToast(apiErrorMessage(err) ?? 'Delete failed', 'err')
  }
}

// ── UI helpers ─────────────────────────────────────────────────────────────────

function stateTone(state: string) {
  if (state === 'connected') return 'ok'
  if (state === 'reconnecting') return 'warn'
  if (state === 'refused_address') return 'bad'
  return 'off'
}

// mqtt-svc connects only to brokers at public internet addresses, and only
// while a tutorial uses one of the broker's topics.
function stateLabel(state: string) {
  if (state === 'refused_address') return 'NOT A PUBLIC ADDRESS'
  if (state === 'idle') return 'NO TOPICS IN USE'
  return state.toUpperCase()
}

function stateHint(state: string): string | undefined {
  if (state === 'refused_address')
    return 'TechLearn connects only to brokers at public internet addresses. Change the address, or delete this broker.'
  if (state === 'idle')
    return "No tutorial uses a topic of this broker, so TechLearn isn't connected to it. It connects when a live-data block does."
}

/** Our own broker's state. */
const internalState = computed(() => {
  if (internalStats.value?.status === 'closed') return { text: 'CLOSED', tone: 'off' as const }
  if (internalStats.value?.healthy) return { text: 'HEALTHY', tone: 'ok' as const }
  return { text: 'DEGRADED', tone: 'bad' as const }
})

const internalNumbers = computed(() => {
  const s = internalStats.value
  return [
    { label: 'Active clients', value: s?.active_clients, spark: s?.sparkline },
    { label: 'Topics active', value: s?.topic_count, note: 'subscribed' },
    { label: 'Throughput', value: s?.throughput_pm?.toFixed(0), note: 'msg/min' },
    {
      label: 'Uptime',
      value: s?.uptime_pct != null ? `${s.uptime_pct}%` : null,
      note: s?.uptime_secs != null ? `${fmtUptime(s.uptime_secs)} running` : 'Not measured yet',
    },
  ]
})

const bridgeColumns = [
  { key: 'name', label: 'Bridge' },
  { key: 'url', label: 'Host', class: 'w-full' },
  { key: 'tls', label: 'TLS', wide: true },
  { key: 'state', label: 'State' },
  { key: 'topics', label: 'Topics', class: 'sm:text-right', wide: true },
  { key: 'rate', label: 'msg/min', class: 'sm:text-right', wide: true },
  { key: 'actions', label: 'Actions', quiet: true },
]
</script>

<template>
  <AdminLayout title="MQTT brokers &amp; bridges">
    <template #meta>
      <p class="mt-1 flex items-center gap-1.5 text-[13px] text-b-muted">
        <AppIcon icon="lock-outline" size="15" /> Broker passwords are stored encrypted
      </p>
    </template>
    <template #actions>
      <button type="button" class="btn btn-primary" @click="openCreate">
        <AppIcon icon="add-outline" size="17" /> Add bridge
      </button>
    </template>

    <div v-if="loading" role="status" aria-label="Loading" class="space-y-6">
      <div class="skeleton h-40" />
      <div class="skeleton h-48" />
      <div class="skeleton h-64" />
    </div>

    <div v-else class="space-y-9">
      <!-- Our own broker -->
      <section aria-labelledby="internal">
        <div class="mb-3 flex flex-wrap items-baseline gap-x-3 gap-y-1">
          <h2 id="internal" class="display text-[17px] font-semibold">Internal Mosquitto</h2>
          <p class="font-mono text-[12px] text-b-muted">
            mqtt://mosquitto:1883 · {{ internalStats?.broker_version ?? '—' }}
          </p>
          <StatusDot class="text-[13px] lowercase sm:ml-auto" v-bind="internalState" />
          <p v-if="internalStats?.message" class="w-full text-[13px] text-b-muted">
            {{ internalStats.message }}
          </p>
        </div>
        <StatRow :items="internalNumbers" />
      </section>

      <!-- Brokers of others -->
      <section aria-labelledby="bridges">
        <h2 id="bridges" class="display mb-3 text-[17px] font-semibold">
          External bridges <span class="count ml-1">{{ bridges.length }}</span>
        </h2>
        <DataTable label="External bridges" :columns="bridgeColumns" :rows="bridges" row-key="id">
          <template #empty>
            <p>No external bridges configured</p>
            <button type="button" class="link mt-3" @click="openCreate">
              Add your first bridge
            </button>
          </template>
          <template #cell-name="{ row }">
            <span class="font-medium">{{ row.name }}</span>
          </template>
          <template #cell-url="{ row }">
            <span class="font-mono text-[12px] text-b-ink2 break-all">{{ row.url }}</span>
          </template>
          <template #cell-tls="{ row }">
            <span class="whitespace-nowrap text-b-ink2">{{ row.tls_version ?? 'none' }}</span>
          </template>
          <template #cell-state="{ row }">
            <StatusDot
              class="lowercase"
              :tone="stateTone(row.state)"
              :text="stateLabel(row.state)"
              :title="stateHint(row.state)"
            />
          </template>
          <template #cell-topics="{ row }">
            <span class="count">{{ row.topics }}</span>
          </template>
          <template #cell-rate="{ row }">
            <span class="count">{{ row.throughput_pm.toFixed(1) }}</span>
          </template>
          <template #cell-actions="{ row }">
            <div class="flex justify-end gap-1 max-sm:-ml-2 max-sm:justify-start">
              <button
                type="button"
                class="btn-icon"
                title="Edit"
                :aria-label="`Edit ${row.name}`"
                @click="openEdit(row)"
              >
                <AppIcon icon="edit-outline" size="17" />
              </button>
              <button
                type="button"
                class="btn-icon hover:!text-st-danger"
                title="Delete"
                :aria-label="`Delete ${row.name}`"
                @click="deleteBroker(row.id)"
              >
                <AppIcon icon="delete-outline" size="17" />
              </button>
            </div>
          </template>
        </DataTable>
      </section>

      <!-- A topic on the left filters the messages on the right -->
      <div class="grid gap-x-5 gap-y-9 md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
        <section aria-labelledby="topics" class="flex flex-col">
          <div class="mb-3 flex min-h-8 items-center gap-2">
            <h2 id="topics" class="display text-[17px] font-semibold">Topic browser</h2>
            <span class="count">{{ topics.length }}</span>
            <button
              v-if="selectedTopic"
              type="button"
              class="link ml-auto text-[13px]"
              @click="selectedTopic = null"
            >
              Clear filter
            </button>
          </div>
          <div class="panel max-h-80 flex-1 overflow-y-auto p-1.5">
            <p v-if="topics.length === 0" class="px-4 py-10 text-center text-[13.5px] text-b-muted">
              No topics seen yet. Only topics that tutorials use are shown.
            </p>
            <button
              v-for="t in topics"
              :key="t.topic"
              type="button"
              class="flex w-full items-baseline gap-3 rounded-chip px-2.5 py-2 text-left transition-colors hover:bg-b-surface2 aria-pressed:bg-brand/8 aria-pressed:text-brand"
              :aria-pressed="selectedTopic === t.topic"
              @click="selectedTopic = selectedTopic === t.topic ? null : t.topic"
            >
              <span class="min-w-0 flex-1 font-mono text-[12px] break-all">{{ t.topic }}</span>
              <span class="count shrink-0">{{ t.count }}×</span>
            </button>
          </div>
        </section>

        <section aria-labelledby="tail" class="flex min-w-0 flex-col">
          <div class="mb-3 flex min-h-8 items-center gap-2">
            <h2 id="tail" class="display text-[17px] font-semibold">Payload tail</h2>
            <span class="count">{{ filteredTail.length }} msgs</span>
            <StatusDot
              v-if="!selectedTopic"
              class="ml-auto text-[13px] lowercase"
              tone="ok"
              text="LIVE"
            />
          </div>
          <div
            class="panel max-h-80 flex-1 overflow-y-auto p-1.5"
            tabindex="0"
            role="region"
            aria-labelledby="tail"
          >
            <p
              v-if="filteredTail.length === 0"
              class="px-4 py-10 text-center text-[13.5px] text-b-muted"
            >
              No messages yet…
            </p>
            <ul v-else class="font-mono text-[12px] leading-5">
              <li
                v-for="(msg, i) in filteredTail"
                :key="i"
                class="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 rounded-chip px-2.5 py-1 hover:bg-b-surface2 sm:grid-cols-[auto_minmax(0,1fr)_minmax(0,1fr)]"
              >
                <span class="text-b-muted">{{ fmtTs(msg.ts) }}</span>
                <span class="min-w-0"
                  ><span class="block truncate text-b-ink2" :title="msg.topic">{{
                    msg.topic
                  }}</span></span
                >
                <span class="min-w-0 max-sm:col-start-2"
                  ><span class="block truncate font-medium" :title="msg.value">{{
                    msg.value
                  }}</span></span
                >
              </li>
            </ul>
          </div>
        </section>
      </div>
    </div>

    <AdminDialog v-model="showModal" :title="editingId ? 'Edit bridge' : 'Add bridge'" width="540">
      <form id="bridge" class="space-y-4" @submit.prevent="saveBroker">
        <div>
          <label class="field-label" for="bridge-name">Bridge name</label>
          <input
            id="bridge-name"
            v-model="form.name"
            required
            class="field"
            placeholder="Lab sensors"
          />
        </div>
        <div>
          <label class="field-label" for="bridge-url">Broker URL</label>
          <input
            id="bridge-url"
            v-model="form.url"
            required
            class="field font-mono"
            placeholder="mqtt://192.168.1.100:1883"
            aria-describedby="bridge-url-note"
          />
          <p id="bridge-url-note" class="mt-1.5 text-[12.5px] text-b-muted">
            Supports <code class="font-mono">mqtt://</code> and
            <code class="font-mono">mqtts://</code>
          </p>
        </div>
        <div class="grid gap-4 sm:grid-cols-2 sm:items-end">
          <div>
            <label class="field-label" for="bridge-user">Username (optional)</label>
            <input
              id="bridge-user"
              v-model="form.username"
              autocomplete="off"
              class="field"
              placeholder="myuser"
            />
          </div>
          <div>
            <label class="field-label" for="bridge-password">{{
              editingId ? 'New password (leave blank to keep)' : 'Password (optional)'
            }}</label>
            <input
              id="bridge-password"
              v-model="form.password"
              type="password"
              autocomplete="new-password"
              class="field"
              placeholder="••••••••"
            />
          </div>
          <div>
            <label class="field-label" for="bridge-qos">Default QoS</label>
            <select id="bridge-qos" v-model.number="form.qos_default" class="field">
              <option :value="0">0 — At most once</option>
              <option :value="1">1 — At least once</option>
              <option :value="2">2 — Exactly once</option>
            </select>
          </div>
          <div>
            <label class="field-label" for="bridge-delay">Reconnect delay (ms)</label>
            <input
              id="bridge-delay"
              v-model.number="form.reconnect_delay_ms"
              type="number"
              min="500"
              class="field"
            />
          </div>
        </div>
        <div class="flex flex-wrap gap-x-6 gap-y-2 text-[14px]">
          <label class="flex cursor-pointer items-center gap-2">
            <input v-model="form.active" type="checkbox" class="size-4 accent-brand" /> Active
          </label>
          <label class="flex cursor-pointer items-center gap-2">
            <input v-model="form.bridge_enabled" type="checkbox" class="size-4 accent-brand" />
            Mosquitto bridge
          </label>
        </div>
        <div aria-live="polite">
          <p
            v-if="testResult"
            class="flex items-start gap-2 rounded-brand px-3 py-2.5 text-[13.5px] leading-5"
            :class="
              testResult.status === 'ok'
                ? 'bg-st-success-tint text-st-success'
                : 'bg-st-danger-tint text-st-danger'
            "
          >
            <AppIcon
              :icon="testResult.status === 'ok' ? 'check-circle-outline' : 'error-outline'"
              size="17"
              class="mt-0.5 shrink-0"
            />
            {{ testResult.message }}
          </p>
        </div>
      </form>
      <template #actions>
        <button
          v-if="editingId"
          type="button"
          class="btn mr-auto"
          :disabled="!!testing"
          @click="testBroker"
        >
          <AppIcon icon="wifi-tethering-outline" size="17" />
          {{ testing ? 'Testing…' : 'Test connection' }}
        </button>
        <button type="button" class="btn" @click="showModal = false">Cancel</button>
        <button type="submit" form="bridge" class="btn btn-primary" :disabled="saving">
          {{ saving ? 'Saving…' : editingId ? 'Save changes' : 'Add bridge' }}
        </button>
      </template>
    </AdminDialog>
  </AdminLayout>
</template>
