<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import api from '@/composables/useApi'
import AdminLayout from '@/components/admin/AdminLayout.vue'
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
const deleteConfirm = ref<string | null>(null)
const toast = ref<{ msg: string; type: 'ok' | 'err' } | null>(null)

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
  toast.value = { msg, type }
  setTimeout(() => {
    toast.value = null
  }, 3500)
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

function sparklinePath(data: number[]): string {
  if (!data.length) return ''
  const w = 80,
    h = 28
  const max = Math.max(...data, 1)
  const pts = data.map((v, i) => {
    const x = (i / (data.length - 1)) * w
    const y = h - (v / max) * h
    return `${x},${y}`
  })
  return `M ${pts.join(' L ')}`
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
  try {
    await api.delete(`/mqtt/brokers/${id}`)
    showToast('Bridge removed', 'ok')
    deleteConfirm.value = null
    await fetchAll()
  } catch (err: any) {
    showToast(apiErrorMessage(err) ?? 'Delete failed', 'err')
  }
}

// ── UI helpers ─────────────────────────────────────────────────────────────────

function stateClasses(state: string) {
  if (state === 'connected') return 'bg-emerald-50 text-emerald-700 border-emerald-200'
  if (state === 'reconnecting') return 'bg-amber-50 text-amber-700 border-amber-200'
  if (state === 'refused_address') return 'bg-red-50 text-red-700 border-red-200'
  return 'bg-gray-100 text-gray-500 border-gray-200'
}

function stateDot(state: string) {
  if (state === 'connected') return 'bg-emerald-500'
  if (state === 'reconnecting') return 'bg-amber-400'
  if (state === 'refused_address') return 'bg-red-500'
  return 'bg-gray-400'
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

function topicColor(topic: string): string {
  const colors = [
    'bg-blue-100 text-blue-700',
    'bg-purple-100 text-purple-700',
    'bg-teal-100 text-teal-700',
    'bg-orange-100 text-orange-700',
    'bg-pink-100 text-pink-700',
  ]
  let h = 0
  for (let i = 0; i < topic.length; i++) h = (h * 31 + topic.charCodeAt(i)) & 0xffff
  return colors[h % colors.length]
}
</script>

<template>
  <AdminLayout>
    <!-- ── Main ───────────────────────────────────────────────────────────────── -->
    <div class="flex-1 flex flex-col min-w-0">
      <!-- Header -->
      <header class="h-14 bg-white border-b border-gray-200 flex items-center px-8 gap-3">
        <div>
          <p class="text-[10px] font-semibold text-gray-400 tracking-wider">PLATFORM / MQTT</p>
          <h1 class="text-sm font-bold text-gray-900 leading-tight">MQTT brokers &amp; bridges</h1>
        </div>
        <div class="flex items-center gap-1.5 ml-4">
          <AppIcon icon="lock-outline" size="14" class="text-gray-400" />
          <span class="text-[11px] text-gray-400">AES-256-GCM at rest · key rotated 12d ago</span>
        </div>
        <div class="ml-auto flex items-center gap-2">
          <button
            class="flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-blue-600 text-white hover:bg-blue-700 transition-colors"
            @click="openCreate"
          >
            <AppIcon icon="add-outline" size="16" />
            Add bridge
          </button>
        </div>
      </header>

      <!-- Toast -->
      <Transition name="fade">
        <div
          v-if="toast"
          class="mx-8 mt-4 flex items-center gap-2 px-4 py-2.5 rounded-lg text-xs font-medium border"
          :class="
            toast.type === 'ok'
              ? 'bg-green-50 text-green-800 border-green-200'
              : 'bg-red-50 text-red-800 border-red-200'
          "
        >
          <AppIcon
            :icon="toast.type === 'ok' ? 'check-circle-outline' : 'error-outline'"
            size="16"
          />
          {{ toast.msg }}
        </div>
      </Transition>

      <main class="flex-1 p-8 space-y-6 overflow-y-auto">
        <!-- Skeleton -->
        <template v-if="loading">
          <div class="h-40 bg-white rounded-xl border border-gray-200 animate-pulse" />
          <div class="h-48 bg-white rounded-xl border border-gray-200 animate-pulse" />
          <div class="h-64 bg-white rounded-xl border border-gray-200 animate-pulse" />
        </template>

        <template v-else>
          <!-- ── Internal broker card ──────────────────────────────────────────── -->
          <div class="bg-white rounded-xl border border-gray-200 p-6">
            <div class="flex items-start justify-between mb-5">
              <div class="flex items-center gap-3">
                <div
                  class="w-9 h-9 rounded-xl bg-blue-50 flex items-center justify-center shrink-0"
                >
                  <AppIcon icon="sensors-outline" size="20" class="text-blue-600" />
                </div>
                <div>
                  <p class="text-sm font-bold text-gray-900">Internal Mosquitto</p>
                  <p class="text-[11px] text-gray-400 font-mono">mqtt://mosquitto:1883</p>
                  <p v-if="internalStats?.message" class="text-[11px] text-gray-500 mt-0.5">
                    {{ internalStats.message }}
                  </p>
                </div>
              </div>
              <div class="flex items-center gap-2">
                <span
                  v-if="internalStats?.status === 'closed'"
                  class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-bold border bg-gray-50 text-gray-600 border-gray-200"
                  :title="internalStats.message"
                >
                  <span class="w-1.5 h-1.5 rounded-full bg-gray-400 inline-block"></span>
                  CLOSED
                </span>
                <span
                  v-else-if="internalStats?.healthy"
                  class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-bold border bg-emerald-50 text-emerald-700 border-emerald-200"
                >
                  <span class="w-1.5 h-1.5 rounded-full bg-emerald-500 inline-block"></span>
                  HEALTHY
                </span>
                <span
                  v-else
                  class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-bold border bg-red-50 text-red-700 border-red-200"
                >
                  <span class="w-1.5 h-1.5 rounded-full bg-red-500 inline-block"></span>
                  DEGRADED
                </span>
                <span class="text-[11px] text-gray-400">{{
                  internalStats?.broker_version ?? '—'
                }}</span>
              </div>
            </div>

            <!-- KPI row -->
            <div class="grid grid-cols-4 gap-4">
              <!-- Active clients -->
              <div class="bg-gray-50 rounded-xl p-4">
                <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-wider mb-1">
                  Active clients
                </p>
                <p class="text-2xl font-bold text-gray-900">
                  {{ internalStats?.active_clients ?? 0 }}
                </p>
                <svg
                  class="mt-2 w-20 h-7 overflow-visible"
                  viewBox="0 0 80 28"
                  preserveAspectRatio="none"
                >
                  <path
                    :d="sparklinePath(internalStats?.sparkline ?? [])"
                    fill="none"
                    stroke="#3b82f6"
                    stroke-width="1.5"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  />
                </svg>
              </div>
              <!-- Topics active -->
              <div class="bg-gray-50 rounded-xl p-4">
                <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-wider mb-1">
                  Topics active
                </p>
                <p class="text-2xl font-bold text-gray-900">
                  {{ internalStats?.topic_count ?? 0 }}
                </p>
                <p class="text-[11px] text-gray-400 mt-2">subscribed</p>
              </div>
              <!-- Throughput -->
              <div class="bg-gray-50 rounded-xl p-4">
                <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-wider mb-1">
                  Throughput
                </p>
                <p class="text-2xl font-bold text-gray-900">
                  {{ (internalStats?.throughput_pm ?? 0).toFixed(0) }}
                </p>
                <p class="text-[11px] text-gray-400 mt-2">msg/min</p>
              </div>
              <!-- Uptime -->
              <div class="bg-gray-50 rounded-xl p-4">
                <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-wider mb-1">
                  Uptime
                </p>
                <p class="text-2xl font-bold text-gray-900">
                  {{ internalStats?.uptime_pct != null ? `${internalStats.uptime_pct}%` : '—' }}
                </p>
                <p class="text-[11px] text-gray-400 mt-2">
                  {{
                    internalStats?.uptime_secs != null
                      ? `${fmtUptime(internalStats.uptime_secs)} running`
                      : 'Not measured yet'
                  }}
                </p>
              </div>
            </div>
          </div>

          <!-- ── External bridges table ─────────────────────────────────────────── -->
          <div class="bg-white rounded-xl border border-gray-200 overflow-hidden">
            <div class="px-6 py-4 border-b border-gray-100 flex items-center gap-2">
              <AppIcon icon="device-hub-outline" size="16" class="text-gray-400" />
              <h2 class="text-sm font-semibold text-gray-900">External bridges</h2>
              <span class="ml-1 text-[11px] text-gray-400">{{ bridges.length }}</span>
            </div>

            <div
              v-if="bridges.length === 0"
              class="flex flex-col items-center justify-center py-14 text-center"
            >
              <AppIcon icon="device-hub-outline" size="40" class="text-gray-200 mb-3" />
              <p class="text-sm text-gray-400">No external bridges configured</p>
              <button class="mt-3 text-xs text-blue-600 hover:underline" @click="openCreate">
                Add your first bridge
              </button>
            </div>

            <table v-else class="w-full text-left text-sm">
              <thead>
                <tr class="border-b border-gray-100 bg-gray-50">
                  <th
                    class="px-6 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Bridge
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Host
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    TLS
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    State
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider text-right"
                  >
                    Topics
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider text-right"
                  >
                    msg/min
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  ></th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="b in bridges"
                  :key="b.id"
                  class="border-b border-gray-50 hover:bg-gray-50 transition-colors"
                >
                  <td class="px-6 py-3">
                    <p class="font-medium text-gray-900 text-xs">{{ b.name }}</p>
                  </td>
                  <td class="px-4 py-3">
                    <p class="font-mono text-[11px] text-gray-500">{{ b.url }}</p>
                  </td>
                  <td class="px-4 py-3">
                    <span v-if="b.tls_version" class="text-[11px] text-emerald-600 font-medium">{{
                      b.tls_version
                    }}</span>
                    <span v-else class="text-[11px] text-gray-400">none</span>
                  </td>
                  <td class="px-4 py-3">
                    <span
                      class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[10px] font-bold border"
                      :class="stateClasses(b.state)"
                      :title="stateHint(b.state)"
                    >
                      <span
                        class="w-1.5 h-1.5 rounded-full inline-block"
                        :class="stateDot(b.state)"
                      ></span>
                      {{ stateLabel(b.state) }}
                    </span>
                  </td>
                  <td class="px-4 py-3 text-right font-mono text-xs text-gray-600">
                    {{ b.topics }}
                  </td>
                  <td class="px-4 py-3 text-right font-mono text-xs text-gray-600">
                    {{ b.throughput_pm.toFixed(1) }}
                  </td>
                  <td class="px-4 py-3">
                    <div class="flex items-center justify-end gap-1">
                      <button
                        class="p-1.5 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100 transition-colors"
                        title="Edit"
                        @click="openEdit(b)"
                      >
                        <AppIcon icon="edit-outline" size="16" />
                      </button>
                      <button
                        class="p-1.5 rounded-lg text-gray-400 hover:text-red-600 hover:bg-red-50 transition-colors"
                        title="Delete"
                        @click="deleteConfirm = b.id"
                      >
                        <AppIcon icon="delete-outline" size="16" />
                      </button>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- ── Topic browser + Payload tail ──────────────────────────────────── -->
          <div class="grid grid-cols-2 gap-4">
            <!-- Topic browser -->
            <div class="bg-white rounded-xl border border-gray-200 overflow-hidden flex flex-col">
              <div class="px-5 py-3.5 border-b border-gray-100 flex items-center gap-2">
                <AppIcon icon="topic-outline" size="16" class="text-gray-400" />
                <h3 class="text-xs font-semibold text-gray-900">Topic browser</h3>
                <span class="ml-1 text-[11px] text-gray-400">{{ topics.length }}</span>
                <button
                  v-if="selectedTopic"
                  class="ml-auto text-[10px] text-blue-600 hover:underline"
                  @click="selectedTopic = null"
                >
                  Clear filter
                </button>
              </div>
              <div class="overflow-y-auto max-h-72">
                <div
                  v-if="topics.length === 0"
                  class="flex flex-col items-center justify-center py-10 text-center"
                >
                  <AppIcon icon="topic-outline" size="32" class="text-gray-200 mb-2" />
                  <p class="text-xs text-gray-400">
                    No topics seen yet. Only topics that tutorials use are shown.
                  </p>
                </div>
                <button
                  v-for="t in topics"
                  :key="t.topic"
                  class="w-full flex items-center gap-3 px-5 py-2.5 border-b border-gray-50 hover:bg-gray-50 transition-colors text-left"
                  :class="selectedTopic === t.topic ? 'bg-blue-50' : ''"
                  @click="selectedTopic = selectedTopic === t.topic ? null : t.topic"
                >
                  <span
                    class="text-[10px] font-semibold px-1.5 py-0.5 rounded"
                    :class="topicColor(t.topic.split('/')[0])"
                  >
                    {{ t.topic.split('/')[0] }}
                  </span>
                  <span class="flex-1 font-mono text-[11px] text-gray-700 truncate">{{
                    t.topic
                  }}</span>
                  <span class="text-[10px] text-gray-400 shrink-0">{{ t.count }}×</span>
                </button>
              </div>
            </div>

            <!-- Payload tail -->
            <div class="bg-gray-900 rounded-xl overflow-hidden flex flex-col">
              <div class="px-5 py-3.5 border-b border-gray-800 flex items-center gap-2">
                <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse shrink-0"></span>
                <h3 class="text-xs font-semibold text-gray-100">Payload tail</h3>
                <span class="ml-1 text-[11px] text-gray-500">{{ filteredTail.length }} msgs</span>
                <span
                  v-if="selectedTopic"
                  class="ml-auto text-[10px] font-mono text-blue-400 truncate max-w-32"
                  >{{ selectedTopic }}</span
                >
                <span v-else class="ml-auto text-[10px] text-gray-500">LIVE</span>
              </div>
              <div class="overflow-y-auto max-h-72 p-2 font-mono text-[11px] space-y-0.5">
                <div
                  v-if="filteredTail.length === 0"
                  class="flex items-center justify-center py-10"
                >
                  <p class="text-gray-600 text-[11px]">No messages yet…</p>
                </div>
                <div
                  v-for="(msg, i) in filteredTail"
                  :key="i"
                  class="flex gap-2 px-2 py-1 rounded hover:bg-gray-800 transition-colors"
                >
                  <span class="text-gray-600 shrink-0 w-20">{{ fmtTs(msg.ts) }}</span>
                  <span class="text-blue-400 shrink-0 truncate max-w-28">{{ msg.topic }}</span>
                  <span class="text-emerald-400 flex-1 truncate">{{ msg.value }}</span>
                </div>
              </div>
            </div>
          </div>
        </template>
      </main>
    </div>

    <!-- ── Add/Edit Bridge Modal ──────────────────────────────────────────────── -->
    <Transition name="modal">
      <div v-if="showModal" class="fixed inset-0 z-40 flex items-center justify-center">
        <div class="absolute inset-0 bg-black/40" @click="showModal = false" />
        <div
          class="relative z-10 bg-white rounded-2xl shadow-2xl w-full max-w-lg mx-4 overflow-hidden"
        >
          <div class="h-14 flex items-center px-6 border-b border-gray-200">
            <h2 class="font-semibold text-gray-900 text-sm">
              {{ editingId ? 'Edit bridge' : 'Add bridge' }}
            </h2>
            <button
              class="ml-auto w-8 h-8 rounded-lg flex items-center justify-center text-gray-400 hover:bg-gray-100"
              @click="showModal = false"
            >
              <AppIcon icon="close-outline" size="18" />
            </button>
          </div>
          <form class="p-6 space-y-4" @submit.prevent="saveBroker">
            <div>
              <label class="block text-xs font-medium text-gray-700 mb-1">Bridge name</label>
              <input v-model="form.name" required class="input-field" placeholder="Lab sensors" />
            </div>
            <div>
              <label class="block text-xs font-medium text-gray-700 mb-1">Broker URL</label>
              <input
                v-model="form.url"
                required
                class="input-field font-mono text-xs"
                placeholder="mqtt://192.168.1.100:1883"
              />
              <p class="text-[11px] text-gray-400 mt-1">
                Supports <code class="font-mono">mqtt://</code> and
                <code class="font-mono">mqtts://</code>
              </p>
            </div>
            <div class="grid grid-cols-2 gap-3">
              <div>
                <label class="block text-xs font-medium text-gray-700 mb-1"
                  >Username (optional)</label
                >
                <input v-model="form.username" class="input-field" placeholder="myuser" />
              </div>
              <div>
                <label class="block text-xs font-medium text-gray-700 mb-1">
                  {{ editingId ? 'New password (leave blank to keep)' : 'Password (optional)' }}
                </label>
                <input
                  v-model="form.password"
                  type="password"
                  class="input-field"
                  placeholder="••••••••"
                />
              </div>
            </div>
            <div class="grid grid-cols-2 gap-3">
              <div>
                <label class="block text-xs font-medium text-gray-700 mb-1">Default QoS</label>
                <select v-model.number="form.qos_default" class="input-field">
                  <option :value="0">0 — At most once</option>
                  <option :value="1">1 — At least once</option>
                  <option :value="2">2 — Exactly once</option>
                </select>
              </div>
              <div>
                <label class="block text-xs font-medium text-gray-700 mb-1"
                  >Reconnect delay (ms)</label
                >
                <input
                  v-model.number="form.reconnect_delay_ms"
                  type="number"
                  min="500"
                  class="input-field"
                />
              </div>
            </div>
            <div class="flex items-center gap-6">
              <label class="flex items-center gap-2 cursor-pointer">
                <input v-model="form.active" type="checkbox" class="rounded" />
                <span class="text-xs font-medium text-gray-700">Active</span>
              </label>
              <label class="flex items-center gap-2 cursor-pointer">
                <input v-model="form.bridge_enabled" type="checkbox" class="rounded" />
                <span class="text-xs font-medium text-gray-700">Mosquitto bridge</span>
              </label>
            </div>

            <!-- Test result -->
            <div
              v-if="testResult"
              class="flex items-center gap-2 py-2 px-3 rounded-lg text-xs border"
              :class="
                testResult.status === 'ok'
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : 'bg-red-50 text-red-700 border-red-200'
              "
            >
              <AppIcon
                :icon="testResult.status === 'ok' ? 'check-circle-outline' : 'error-outline'"
                size="14"
              />
              {{ testResult.message }}
            </div>

            <div class="flex items-center gap-2 pt-2 border-t border-gray-100">
              <button
                v-if="editingId"
                type="button"
                :disabled="!!testing"
                class="flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border border-gray-200 text-gray-600 hover:bg-gray-50 transition-colors disabled:opacity-50"
                @click="testBroker"
              >
                <AppIcon
                  :icon="testing ? 'progress-activity-outline' : 'wifi-tethering-outline'"
                  size="14"
                  :class="testing ? 'animate-spin' : ''"
                />
                {{ testing ? 'Testing…' : 'Test connection' }}
              </button>
              <div class="flex-1" />
              <button
                type="button"
                class="px-4 py-2 rounded-lg text-xs text-gray-600 hover:bg-gray-100 transition-colors"
                @click="showModal = false"
              >
                Cancel
              </button>
              <button
                type="submit"
                :disabled="saving"
                class="flex items-center gap-1.5 px-5 py-2 rounded-lg text-xs font-semibold bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50 transition-colors"
              >
                <AppIcon
                  icon="progress-activity-outline"
                  size="14"
                  v-if="saving"
                  class="animate-spin"
                />
                {{ saving ? 'Saving…' : editingId ? 'Save changes' : 'Add bridge' }}
              </button>
            </div>
          </form>
        </div>
      </div>
    </Transition>

    <!-- ── Delete Confirm ─────────────────────────────────────────────────────── -->
    <Transition name="modal">
      <div v-if="deleteConfirm" class="fixed inset-0 z-50 flex items-center justify-center">
        <div class="absolute inset-0 bg-black/40" @click="deleteConfirm = null" />
        <div class="relative z-10 bg-white rounded-2xl shadow-2xl w-full max-w-sm mx-4 p-6">
          <h3 class="font-semibold text-gray-900 mb-2 text-sm">Remove bridge?</h3>
          <p class="text-xs text-gray-500 mb-6">
            This will permanently remove the bridge configuration. The subscriber task will stop
            within 30 seconds.
          </p>
          <div class="flex justify-end gap-3">
            <button
              class="px-4 py-2 rounded-lg text-xs text-gray-600 hover:bg-gray-100 transition-colors"
              @click="deleteConfirm = null"
            >
              Cancel
            </button>
            <button
              class="px-4 py-2 rounded-lg text-xs font-semibold bg-red-600 text-white hover:bg-red-700 transition-colors"
              @click="deleteBroker(deleteConfirm!)"
            >
              Remove
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </AdminLayout>
</template>

<style scoped>
.input-field {
  width: 100%;
  padding: 0.5rem 0.75rem;
  border: 1px solid #e5e7eb;
  border-radius: var(--brand-radius);
  font-size: 0.8125rem;
  color: #111827;
  background: white;
  outline: none;
  transition: border-color 0.15s;
}
.input-field:focus {
  border-color: #2563eb;
}
@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}
.animate-spin {
  animation: spin 0.8s linear infinite;
}
@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.4;
  }
}
.animate-pulse {
  animation: pulse 1.5s ease-in-out infinite;
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s;
}
.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}
</style>
