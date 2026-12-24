<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import api from '@/composables/useApi'
import { countOf } from '@/utils/paging'
import AdminLayout from '@/components/admin/AdminLayout.vue'

interface Stats {
  total_users: number
  total_tutorials: number
  published_tutorials: number
  total_assets: number
}

interface ActiveLock {
  tutorial_id: string
  locked_by_id: string
  locked_by_name: string
  since: string
}

const stats = ref<Stats | null>(null)
const loading = ref(true)
const locks = ref<ActiveLock[]>([])
const locksLoading = ref(true)
const forceReleasing = ref<string | null>(null)
const toast = ref<{ msg: string; type: 'ok' | 'err' } | null>(null)

function showToast(msg: string, type: 'ok' | 'err') {
  toast.value = { msg, type }
  setTimeout(() => {
    toast.value = null
  }, 3000)
}

async function fetchLocks() {
  locksLoading.value = true
  try {
    const res = await api.get('/tutorials/admin/locks')
    locks.value = Array.isArray(res.data) ? res.data : []
  } catch {
    /* ignore */
  } finally {
    locksLoading.value = false
  }
}

async function forceRelease(tutorialId: string) {
  forceReleasing.value = tutorialId
  try {
    await api.delete(`/tutorials/admin/locks/${tutorialId}`)
    locks.value = locks.value.filter(l => l.tutorial_id !== tutorialId)
    showToast('Lock released', 'ok')
  } catch {
    showToast('Failed to release lock', 'err')
  } finally {
    forceReleasing.value = null
  }
}

function fmtSince(iso: string) {
  const diff = Date.now() - new Date(iso).getTime()
  const mins = Math.floor(diff / 60000)
  if (mins < 1) return 'just now'
  if (mins < 60) return `${mins}m ago`
  return `${Math.floor(mins / 60)}h ago`
}

onMounted(async () => {
  try {
    const [total_users, total_tutorials, published_tutorials, total_assets] = await Promise.all([
      countOf('/users'),
      countOf('/tutorials'),
      countOf('/tutorials', { status: 'published' }),
      countOf('/assets'),
    ])
    stats.value = { total_users, total_tutorials, published_tutorials, total_assets }
  } catch {
    /* show partial */
  } finally {
    loading.value = false
  }

  await fetchLocks()
})

// kept for quick-links grid below
const navItems = [
  { to: '/admin/analytics', label: 'Analytics', icon: 'bar-chart-outline' },
  { to: '/admin/tutorials', label: 'Tutorials', icon: 'article-outline' },
  { to: '/admin/assets', label: 'Asset library', icon: 'perm-media-outline' },
  { to: '/admin/products', label: 'Products', icon: 'inventory-2-outline' },
  { to: '/admin/users', label: 'Users', icon: 'group-outline' },
  { to: '/admin/theme', label: 'Theme', icon: 'palette-outline' },
  { to: '/admin/settings', label: 'Settings', icon: 'settings-outline' },
]

const statCards = [
  {
    key: 'total_users',
    label: 'Total Users',
    icon: 'group-outline',
    color: 'text-blue-500',
    bg: 'bg-blue-50',
  },
  {
    key: 'total_tutorials',
    label: 'All Tutorials',
    icon: 'menu-book-outline',
    color: 'text-purple-500',
    bg: 'bg-purple-50',
  },
  {
    key: 'published_tutorials',
    label: 'Published',
    icon: 'language',
    color: 'text-green-500',
    bg: 'bg-green-50',
  },
  {
    key: 'total_assets',
    label: 'Assets',
    icon: 'perm-media-outline',
    color: 'text-orange-500',
    bg: 'bg-orange-50',
  },
]
</script>

<template>
  <AdminLayout>
    <!-- ── Main content ──────────────────────────────────────────────────────── -->
    <div class="flex-1 flex flex-col min-w-0">
      <!-- Top bar -->
      <header class="h-14 bg-white border-b border-gray-200 flex items-center px-8">
        <h1 class="text-base font-semibold text-gray-900">Platform Overview</h1>
      </header>

      <main class="flex-1 p-8">
        <!-- Stat cards -->
        <div class="grid grid-cols-2 lg:grid-cols-4 gap-5 mb-10">
          <div
            v-for="card in statCards"
            :key="card.key"
            class="bg-white rounded-2xl border border-gray-200 p-5 flex items-start gap-4"
          >
            <div
              :class="['w-10 h-10 rounded-xl flex items-center justify-center shrink-0', card.bg]"
            >
              <AppIcon
                :icon="card.icon"
                size="16"
                :class="['w-5 h-5 flex items-center', card.color]"
              />
            </div>
            <div>
              <p class="text-2xl font-bold text-gray-900">
                <template v-if="loading">—</template>
                <template v-else>{{ (stats as any)?.[card.key] ?? 0 }}</template>
              </p>
              <p class="text-xs text-gray-500 mt-0.5">{{ card.label }}</p>
            </div>
          </div>
        </div>

        <!-- Quick links grid -->
        <h2 class="text-sm font-semibold text-gray-700 mb-4">Quick actions</h2>
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-10">
          <RouterLink
            v-for="item in navItems.filter(n => n.to !== '/admin')"
            :key="item.to"
            :to="item.to"
            class="flex items-center gap-3 bg-white rounded-xl border border-gray-200 px-5 py-4 hover:border-gray-300 hover:shadow-sm transition-all"
          >
            <AppIcon :icon="item.icon" size="22" class="text-gray-400" />
            <span class="text-sm font-medium text-gray-800">{{ item.label }}</span>
            <AppIcon icon="chevron-right-outline" size="16" class="text-gray-300 ml-auto" />
          </RouterLink>
        </div>

        <!-- Active builder locks -->
        <div class="flex items-center justify-between mb-4">
          <h2 class="text-sm font-semibold text-gray-700">Active Builder Locks</h2>
          <button
            class="flex items-center gap-1 text-xs text-gray-400 hover:text-gray-700 transition-colors"
            @click="fetchLocks"
          >
            <AppIcon icon="refresh-outline" size="14" />
            Refresh
          </button>
        </div>

        <!-- Toast -->
        <Transition name="fade">
          <div
            v-if="toast"
            class="fixed top-5 right-5 z-50 flex items-center gap-2 px-4 py-3 rounded-xl shadow-lg text-sm font-medium"
            :class="toast.type === 'ok' ? 'bg-green-500 text-white' : 'bg-red-500 text-white'"
          >
            <AppIcon
              :icon="toast.type === 'ok' ? 'check-circle-outline' : 'error-outline'"
              size="16"
            />
            {{ toast.msg }}
          </div>
        </Transition>

        <div class="bg-white rounded-2xl border border-gray-200 overflow-hidden">
          <div v-if="locksLoading" class="px-6 py-8 text-center">
            <AppIcon
              icon="progress-activity-outline"
              size="32"
              class="text-gray-200 animate-spin mb-2"
            />
            <p class="text-sm text-gray-400">Checking locks…</p>
          </div>
          <div v-else-if="locks.length === 0" class="px-6 py-8 text-center">
            <AppIcon icon="lock-open-right-outline" size="32" class="text-gray-200 mb-2" />
            <p class="text-sm text-gray-400">No active locks</p>
          </div>
          <table v-else class="w-full text-sm">
            <thead>
              <tr class="border-b border-gray-100 bg-gray-50">
                <th
                  class="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide"
                >
                  Tutorial ID
                </th>
                <th
                  class="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide"
                >
                  Locked by
                </th>
                <th
                  class="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide"
                >
                  Since
                </th>
                <th class="px-3 py-3" />
              </tr>
            </thead>
            <tbody class="divide-y divide-gray-100">
              <tr v-for="lock in locks" :key="lock.tutorial_id" class="hover:bg-gray-50">
                <td class="px-5 py-3 font-mono text-xs text-gray-500">{{ lock.tutorial_id }}</td>
                <td class="px-5 py-3 text-gray-800 font-medium">{{ lock.locked_by_name }}</td>
                <td class="px-5 py-3 text-gray-500">{{ fmtSince(lock.since) }}</td>
                <td class="px-3 py-3">
                  <button
                    :disabled="forceReleasing === lock.tutorial_id"
                    class="flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors"
                    :class="
                      forceReleasing === lock.tutorial_id
                        ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                        : 'bg-red-50 text-red-600 hover:bg-red-100'
                    "
                    @click="forceRelease(lock.tutorial_id)"
                  >
                    <AppIcon
                      :icon="
                        forceReleasing === lock.tutorial_id
                          ? 'progress-activity-outline'
                          : 'lock-open-right-outline'
                      "
                      size="14"
                      :class="forceReleasing === lock.tutorial_id ? 'animate-spin' : ''"
                    />
                    {{ forceReleasing === lock.tutorial_id ? 'Releasing…' : 'Force release' }}
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </main>
    </div>
  </AdminLayout>
</template>

<style scoped>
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
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.25s;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
