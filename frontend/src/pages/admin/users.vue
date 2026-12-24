<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { ref, computed, nextTick, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import api from '@/composables/useApi'
import { allPages } from '@/utils/paging'
import AdminLayout from '@/components/admin/AdminLayout.vue'
import { errorText } from '@/utils/secondFactor'
import { apiErrorMessage } from '@/utils/apiError'

const auth = useAuthStore()

const SVG: Record<string, string> = {
  dashboard: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>`,
  bar_chart: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/><line x1="2" y1="20" x2="22" y2="20"/></svg>`,
  article: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>`,
  perm_media: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="2"/><path d="m2 15 6-6 4 4 4-4 6 6"/><circle cx="8.5" cy="8.5" r="1.5"/></svg>`,
  inventory_2: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 8.35V20a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V8.35A2 2 0 0 1 3.26 6.5l8-3.2a2 2 0 0 1 1.48 0l8 3.2A2 2 0 0 1 22 8.35z"/><path d="M6 18h12"/><path d="M6 14h12"/><rect x="8" y="10" width="8" height="4"/></svg>`,
  group: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>`,
  manage_history: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/></svg>`,
  sensors: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5.636 5.636a9 9 0 1 0 12.728 0"/><path d="M8.464 8.464a5 5 0 1 0 7.072 0"/><circle cx="12" cy="12" r="1"/></svg>`,
  palette: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="13.5" cy="6.5" r=".5"/><circle cx="17.5" cy="10.5" r=".5"/><circle cx="8.5" cy="7.5" r=".5"/><circle cx="6.5" cy="12.5" r=".5"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2z"/></svg>`,
  settings: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>`,
  add: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>`,
  check_circle: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>`,
  error: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>`,
  progress_activity: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-6.219-8.56"/></svg>`,
  search: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>`,
  chevron_right: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"/></svg>`,
  more_horiz: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/></svg>`,
  block: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/></svg>`,
  delete: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>`,
}

// ── Types ──────────────────────────────────────────────────────────────────

interface User {
  id: string
  username: string
  email: string
  full_name: string
  role: 'admin' | 'editor' | 'author' | 'student' | 'viewer'
  is_active: boolean
  invite_status: 'active' | 'pending' | 'disabled'
  created_at: string
  last_login: string | null
  second_factor: boolean
}

// ── State ──────────────────────────────────────────────────────────────────

const users = ref<User[]>([])
const loading = ref(true)
const search = ref('')
const roleFilter = ref<'all' | User['role']>('all')
const toast = ref<{ msg: string; type: 'ok' | 'err' } | null>(null)
const menuOpen = ref<string | null>(null) // user id with open ···menu

// Role popover
const roleTarget = ref<User | null>(null)
const roleAnchor = ref<DOMRect | null>(null)
const savingRole = ref(false)

// Invite modal
const showInvite = ref(false)
const inviteEmail = ref('')
const inviteName = ref('')
const inviteRole = ref<User['role']>('student')
const inviting = ref(false)

// Delete confirm
const delTarget = ref<User | null>(null)
const deleting = ref(false)

// Deactivate confirm
const deactivateTarget = ref<User | null>(null)
const deactivating = ref(false)

// Two-step sign-in reset
const resetTarget = ref<User | null>(null)
const resetting = ref(false)
const resetCancel = ref<HTMLButtonElement | null>(null)

const ROLES: User['role'][] = ['admin', 'editor', 'author', 'student']

// ── Counts ─────────────────────────────────────────────────────────────────

const counts = computed(() => ({
  admin: users.value.filter(u => u.role === 'admin' && u.invite_status !== 'pending').length,
  editor: users.value.filter(u => u.role === 'editor' && u.invite_status !== 'pending').length,
  author: users.value.filter(u => u.role === 'author' && u.invite_status !== 'pending').length,
  student: users.value.filter(u => u.role === 'student' && u.invite_status !== 'pending').length,
  pending: users.value.filter(u => u.invite_status === 'pending').length,
}))

// ── Filtered list ──────────────────────────────────────────────────────────

const filtered = computed(() => {
  let list = users.value
  if (roleFilter.value !== 'all') list = list.filter(u => u.role === roleFilter.value)
  if (search.value) {
    const q = search.value.toLowerCase()
    list = list.filter(
      u => u.full_name.toLowerCase().includes(q) || u.email.toLowerCase().includes(q),
    )
  }
  return list
})

// ── Data fetching ──────────────────────────────────────────────────────────

onMounted(async () => {
  try {
    users.value = await allPages('/users')
  } catch {
    showToast('Failed to load users', 'err')
  } finally {
    loading.value = false
  }
})

// ── Toast ──────────────────────────────────────────────────────────────────

function showToast(msg: string, type: 'ok' | 'err') {
  toast.value = { msg, type }
  setTimeout(() => {
    toast.value = null
  }, 3000)
}

// ── Initials avatar ────────────────────────────────────────────────────────

function initials(name: string): string {
  const parts = name.trim().split(/\s+/)
  if (parts.length >= 2) return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
  return name.slice(0, 2).toUpperCase()
}

const AVATAR_COLORS: Record<string, string> = {
  a: 'bg-violet-100 text-violet-700',
  b: 'bg-blue-100 text-blue-700',
  c: 'bg-cyan-100 text-cyan-700',
  d: 'bg-teal-100 text-teal-700',
  e: 'bg-green-100 text-green-700',
  f: 'bg-lime-100 text-lime-700',
  g: 'bg-yellow-100 text-yellow-700',
  h: 'bg-orange-100 text-orange-700',
  i: 'bg-red-100 text-red-700',
  j: 'bg-pink-100 text-pink-700',
  k: 'bg-rose-100 text-rose-700',
  l: 'bg-indigo-100 text-indigo-700',
  m: 'bg-sky-100 text-sky-700',
}

function avatarColor(name: string): string {
  const key = name[0]?.toLowerCase() ?? 'a'
  return AVATAR_COLORS[key] ?? 'bg-gray-100 text-gray-600'
}

// ── Relative time ──────────────────────────────────────────────────────────

function fmtAge(iso: string | null): string {
  if (!iso) return 'never'
  const diff = Date.now() - new Date(iso).getTime()
  const m = Math.floor(diff / 60_000)
  if (m < 2) return 'now'
  if (m < 60) return `${m}m`
  const h = Math.floor(m / 60)
  if (h < 24) return `${h}h`
  const d = Math.floor(h / 24)
  if (d < 7) return `${d}d`
  return `${Math.floor(d / 7)}w`
}

// ── Role popover ───────────────────────────────────────────────────────────

function openRolePopover(user: User, event: MouseEvent) {
  const btn = (event.currentTarget as HTMLElement).closest('button')!
  roleAnchor.value = btn.getBoundingClientRect()
  roleTarget.value = user
  menuOpen.value = null
}

async function setRole(newRole: User['role']) {
  if (!roleTarget.value || roleTarget.value.role === newRole) {
    roleTarget.value = null
    return
  }
  savingRole.value = true
  try {
    const res = await api.put(`/users/${roleTarget.value.id}`, { role: newRole })
    const idx = users.value.findIndex(u => u.id === roleTarget.value!.id)
    if (idx !== -1) users.value[idx] = { ...users.value[idx], ...res.data }
    showToast('Role updated', 'ok')
  } catch {
    showToast('Update failed', 'err')
  } finally {
    savingRole.value = false
    roleTarget.value = null
  }
}

// ── ··· menu ───────────────────────────────────────────────────────────────

function toggleMenu(id: string) {
  menuOpen.value = menuOpen.value === id ? null : id
  roleTarget.value = null
}

// ── Deactivate ─────────────────────────────────────────────────────────────

async function confirmDeactivate() {
  if (!deactivateTarget.value) return
  deactivating.value = true
  try {
    const res = await api.put(`/users/${deactivateTarget.value.id}`, { is_active: false })
    const idx = users.value.findIndex(u => u.id === deactivateTarget.value!.id)
    if (idx !== -1) users.value[idx] = { ...users.value[idx], ...res.data }
    showToast('User deactivated', 'ok')
    deactivateTarget.value = null
  } catch {
    showToast('Failed to deactivate', 'err')
  } finally {
    deactivating.value = false
  }
}

// ── Two-step sign-in reset ─────────────────────────────────────────────────

/** Whether this person must have a second factor and has none yet (ADR-0031). */
function lacksSecondFactor(user: User): boolean {
  return !user.second_factor && (user.role === 'admin' || user.role === 'editor')
}

async function askReset(user: User) {
  resetTarget.value = user
  menuOpen.value = null
  await nextTick()
  resetCancel.value?.focus()
}

async function confirmReset() {
  const target = resetTarget.value
  if (!target) return
  resetting.value = true
  try {
    await api.post('/auth/second-factor/reset', { user_id: target.id })
    users.value = users.value.map(u => (u.id === target.id ? { ...u, second_factor: false } : u))
    showToast('Two-step sign-in reset', 'ok')
    resetTarget.value = null
  } catch (err) {
    showToast(errorText(err, 'Reset failed'), 'err')
  } finally {
    resetting.value = false
  }
}

// ── Delete ─────────────────────────────────────────────────────────────────

async function confirmDelete() {
  if (!delTarget.value) return
  deleting.value = true
  try {
    await api.delete(`/users/${delTarget.value.id}`)
    users.value = users.value.filter(u => u.id !== delTarget.value!.id)
    showToast('User deleted', 'ok')
    delTarget.value = null
  } catch {
    showToast('Delete failed', 'err')
  } finally {
    deleting.value = false
  }
}

// ── Invite ─────────────────────────────────────────────────────────────────

function openInvite() {
  inviteEmail.value = ''
  inviteName.value = ''
  inviteRole.value = 'student'
  showInvite.value = true
}

async function submitInvite() {
  if (!inviteEmail.value || !inviteName.value) return
  inviting.value = true
  try {
    const res = await api.post('/users/invite', {
      email: inviteEmail.value,
      full_name: inviteName.value,
      role: inviteRole.value,
    })
    users.value.push(res.data)
    showToast(`Invite sent to ${inviteEmail.value}`, 'ok')
    showInvite.value = false
  } catch (err: any) {
    showToast(apiErrorMessage(err) ?? 'Invite failed', 'err')
  } finally {
    inviting.value = false
  }
}
</script>

<template>
  <AdminLayout>
    <!-- ── Main ─────────────────────────────────────────────────────────────── -->
    <div class="flex-1 flex flex-col min-w-0">
      <!-- Header -->
      <header class="h-14 bg-white border-b border-gray-200 flex items-center px-8 gap-3">
        <div class="flex-1">
          <p
            class="text-[10px] text-gray-400 uppercase tracking-widest font-medium leading-none mb-1"
          >
            People / Users
          </p>
          <h1 class="text-base font-semibold text-gray-900 leading-none">Users &amp; roles</h1>
        </div>

        <!-- Search -->
        <div class="relative">
          <span
            class="w-4 h-4 flex items-center text-gray-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none"
            v-html="SVG.search"
          ></span>
          <input
            v-model="search"
            type="text"
            placeholder="search users…"
            class="pl-8 pr-3 py-1.5 rounded-lg border border-gray-200 text-sm focus:outline-none focus:border-blue-400 w-48 bg-white"
          />
        </div>

        <!-- Invite -->
        <button
          class="flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm font-medium bg-blue-600 hover:bg-blue-700 text-white transition-colors"
          @click.stop="openInvite"
        >
          <span class="w-4 h-4 flex items-center" v-html="SVG.add"></span>
          Invite
        </button>
      </header>

      <!-- Toast -->
      <Transition name="fade">
        <div
          v-if="toast"
          class="fixed top-5 right-5 z-50 flex items-center gap-2 px-4 py-3 rounded-xl shadow-lg text-sm font-medium"
          :class="toast.type === 'ok' ? 'bg-green-500 text-white' : 'bg-red-500 text-white'"
        >
          <span
            class="w-4 h-4 flex items-center"
            v-html="toast.type === 'ok' ? SVG.check_circle : SVG.error"
          ></span>
          {{ toast.msg }}
        </div>
      </Transition>

      <main class="flex-1 p-8 overflow-auto">
        <!-- ── Role count cards ────────────────────────────────────────────── -->
        <div class="grid grid-cols-5 gap-4 mb-6">
          <div
            v-for="card in [
              { label: 'Admin', value: counts.admin, key: 'admin' },
              { label: 'Editor', value: counts.editor, key: 'editor' },
              { label: 'Author', value: counts.author, key: 'author' },
              { label: 'Student', value: counts.student, key: 'student' },
              { label: 'Invited · Pending', value: counts.pending, key: '_pending' },
            ]"
            :key="card.key"
            class="bg-white rounded-2xl border border-gray-200 px-5 py-4 cursor-pointer transition-colors hover:border-gray-300"
            :class="roleFilter === card.key ? 'ring-1 ring-gray-900' : ''"
            @click.stop="roleFilter = card.key === '_pending' ? roleFilter : (card.key as any)"
          >
            <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-widest mb-2">
              {{ card.label }}
            </p>
            <p class="text-3xl font-bold text-gray-900 tabular-nums">
              <template v-if="loading">—</template>
              <template v-else>{{ card.value }}</template>
            </p>
          </div>
        </div>

        <!-- ── Filter pills ────────────────────────────────────────────────── -->
        <div class="flex items-center gap-2 mb-5">
          <button
            v-for="f in ['all', 'admin', 'editor', 'author', 'student'] as const"
            :key="f"
            class="px-3 py-1 rounded-full text-xs font-medium border transition-colors"
            :class="
              roleFilter === f
                ? 'bg-gray-900 text-white border-gray-900'
                : 'bg-white text-gray-600 border-gray-200 hover:border-gray-300 hover:text-gray-900'
            "
            @click.stop="roleFilter = f"
          >
            {{ f }}
          </button>
        </div>

        <!-- ── Table ──────────────────────────────────────────────────────── -->
        <div class="bg-white rounded-2xl border border-gray-200 overflow-hidden">
          <!-- Loading -->
          <div v-if="loading" class="p-10 text-center">
            <span
              class="w-8 h-8 flex items-center text-gray-300 animate-spin mb-2"
              v-html="SVG.progress_activity"
            ></span>
            <p class="text-sm text-gray-400">Loading users…</p>
          </div>

          <table v-else class="w-full text-sm">
            <thead>
              <tr class="border-b border-gray-100">
                <th
                  class="px-5 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                >
                  User
                </th>
                <th
                  class="px-4 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                >
                  Email
                </th>
                <th
                  class="px-4 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                >
                  Role
                </th>
                <th
                  class="px-4 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                >
                  Status
                </th>
                <th
                  class="px-4 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                >
                  Two-step
                </th>
                <th
                  class="px-4 py-3 text-left text-[10px] font-semibold text-gray-400 uppercase tracking-widest"
                >
                  Last seen
                </th>
                <th class="px-4 py-3 w-10"></th>
              </tr>
            </thead>
            <tbody class="divide-y divide-gray-50">
              <tr v-if="filtered.length === 0">
                <td colspan="7" class="px-5 py-12 text-center text-sm text-gray-400">
                  No users found
                </td>
              </tr>
              <tr
                v-for="user in filtered"
                :key="user.id"
                class="hover:bg-gray-50/60 transition-colors"
              >
                <!-- Avatar + name -->
                <td class="px-5 py-3">
                  <div class="flex items-center gap-3">
                    <div
                      class="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold shrink-0"
                      :class="avatarColor(user.full_name)"
                    >
                      {{ initials(user.full_name) }}
                    </div>
                    <span class="font-medium text-gray-900">{{ user.full_name }}</span>
                  </div>
                </td>

                <!-- Email -->
                <td class="px-4 py-3 text-gray-500 text-sm">{{ user.email }}</td>

                <!-- Role pill + chevron (opens popover) -->
                <td class="px-4 py-3" @click.stop>
                  <button
                    class="flex items-center gap-1.5 px-2.5 py-1 rounded-full border border-blue-200 bg-blue-50 text-blue-700 text-xs font-medium hover:bg-blue-100 transition-colors"
                    @click="openRolePopover(user, $event)"
                  >
                    <span class="w-1.5 h-1.5 rounded-full bg-blue-500 shrink-0"></span>
                    {{ user.role }}
                    <span
                      class="w-3.5 h-3.5 flex items-center text-blue-400"
                      v-html="SVG.chevron_right"
                    ></span>
                  </button>
                </td>

                <!-- Status -->
                <td class="px-4 py-3">
                  <span
                    class="flex items-center gap-1.5 text-sm font-medium"
                    :class="
                      user.invite_status === 'pending'
                        ? 'text-amber-600'
                        : user.is_active
                          ? 'text-green-600'
                          : 'text-gray-400'
                    "
                  >
                    <span
                      class="w-1.5 h-1.5 rounded-full shrink-0"
                      :class="
                        user.invite_status === 'pending'
                          ? 'bg-amber-400'
                          : user.is_active
                            ? 'bg-green-500'
                            : 'bg-gray-300'
                      "
                    ></span>
                    {{
                      user.invite_status === 'pending'
                        ? 'pending'
                        : user.is_active
                          ? 'active'
                          : 'inactive'
                    }}
                  </span>
                </td>

                <!-- Two-step sign-in -->
                <td
                  class="px-4 py-3 text-sm"
                  :class="lacksSecondFactor(user) ? 'text-amber-700' : 'text-gray-600'"
                >
                  {{ user.second_factor ? 'on' : lacksSecondFactor(user) ? 'not set up' : 'off' }}
                </td>

                <!-- Last seen -->
                <td class="px-4 py-3 text-sm text-gray-400 tabular-nums">
                  {{ user.invite_status === 'pending' ? 'invited' : fmtAge(user.last_login) }}
                </td>

                <!-- ··· menu -->
                <td class="px-4 py-3 text-right" @click.stop>
                  <div class="relative inline-block">
                    <button
                      class="p-1.5 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100 transition-colors"
                      :aria-label="`Actions for ${user.full_name}`"
                      :aria-expanded="menuOpen === user.id"
                      @click.stop="toggleMenu(user.id)"
                    >
                      <span class="w-4 h-4 flex items-center" v-html="SVG.more_horiz"></span>
                    </button>
                    <Transition name="pop">
                      <div
                        v-if="menuOpen === user.id"
                        class="absolute right-0 top-full mt-1 z-30 bg-white border border-gray-200 rounded-xl shadow-lg py-1 min-w-[140px]"
                        @click.stop
                      >
                        <button
                          v-if="user.is_active && user.invite_status !== 'pending'"
                          class="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 transition-colors"
                          @click="
                            () => {
                              deactivateTarget = user
                              menuOpen = null
                            }
                          "
                        >
                          Deactivate
                        </button>
                        <button
                          v-if="user.second_factor && user.id !== auth.user?.id"
                          class="w-full whitespace-nowrap text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 transition-colors"
                          @click="askReset(user)"
                        >
                          Reset two-step sign-in
                        </button>
                        <button
                          v-if="user.id !== auth.user?.id"
                          class="w-full text-left px-4 py-2 text-sm text-red-600 hover:bg-red-50 transition-colors"
                          @click="
                            () => {
                              delTarget = user
                              menuOpen = null
                            }
                          "
                        >
                          Delete
                        </button>
                      </div>
                    </Transition>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </main>
    </div>

    <!-- ── Role popover ────────────────────────────────────────────────────── -->
    <Transition name="pop">
      <div
        v-if="roleTarget"
        class="fixed z-40 bg-white border border-gray-200 rounded-xl shadow-lg py-1 min-w-[140px]"
        :style="{
          top: `${(roleAnchor?.bottom ?? 0) + 6}px`,
          left: `${roleAnchor?.left ?? 0}px`,
        }"
        @click.stop
      >
        <p
          class="px-4 py-2 text-[10px] font-semibold text-gray-400 uppercase tracking-widest border-b border-gray-100"
        >
          Change role
        </p>
        <button
          v-for="r in ROLES"
          :key="r"
          class="w-full text-left px-4 py-2 text-sm transition-colors flex items-center gap-2"
          :class="
            roleTarget.role === r
              ? 'text-blue-600 font-medium bg-blue-50'
              : 'text-gray-700 hover:bg-gray-50'
          "
          :disabled="savingRole"
          @click="setRole(r)"
        >
          <span
            class="w-1.5 h-1.5 rounded-full"
            :class="roleTarget.role === r ? 'bg-blue-500' : 'bg-gray-200'"
          ></span>
          {{ r }}
          <span
            v-if="savingRole && roleTarget.role !== r"
            class="ml-auto w-3.5 h-3.5 flex items-center text-gray-300 animate-spin"
            v-html="SVG.progress_activity"
          ></span>
        </button>
      </div>
    </Transition>

    <!-- ── Invite modal ────────────────────────────────────────────────────── -->
    <Transition name="modal">
      <div
        v-if="showInvite"
        class="fixed inset-0 z-40 flex items-center justify-center bg-black/40"
        @click.self="showInvite = false"
      >
        <div
          class="bg-white rounded-2xl shadow-xl w-full max-w-sm mx-4 overflow-hidden"
          @click.stop
        >
          <div class="px-6 py-5 border-b border-gray-100">
            <h2 class="font-semibold text-gray-900">Invite a user</h2>
            <p class="text-xs text-gray-400 mt-0.5">
              They'll receive an email to set their password.
            </p>
          </div>
          <div class="p-6 space-y-4">
            <div>
              <label class="block text-xs font-medium text-gray-600 mb-1.5">Full name</label>
              <input
                v-model="inviteName"
                type="text"
                placeholder="Jane Smith"
                class="w-full px-3 py-2 rounded-lg border border-gray-200 text-sm focus:outline-none focus:border-blue-400"
              />
            </div>
            <div>
              <label class="block text-xs font-medium text-gray-600 mb-1.5">Email address</label>
              <input
                v-model="inviteEmail"
                type="email"
                placeholder="jane@example.com"
                class="w-full px-3 py-2 rounded-lg border border-gray-200 text-sm focus:outline-none focus:border-blue-400"
              />
            </div>
            <div>
              <label class="block text-xs font-medium text-gray-600 mb-1.5">Role</label>
              <div class="flex gap-2 flex-wrap">
                <button
                  v-for="r in ROLES"
                  :key="r"
                  class="px-3 py-1.5 rounded-full text-xs font-medium border transition-colors"
                  :class="
                    inviteRole === r
                      ? 'bg-gray-900 text-white border-gray-900'
                      : 'bg-white text-gray-600 border-gray-200 hover:border-gray-400'
                  "
                  @click="inviteRole = r"
                >
                  {{ r }}
                </button>
              </div>
            </div>
          </div>
          <div class="px-6 pb-5 flex justify-end gap-2">
            <button
              class="px-4 py-2 rounded-lg text-sm text-gray-600 hover:bg-gray-100 transition-colors"
              @click="showInvite = false"
            >
              Cancel
            </button>
            <button
              :disabled="inviting || !inviteEmail || !inviteName"
              class="px-4 py-2 rounded-lg text-sm font-medium text-white transition-colors"
              :class="
                inviting || !inviteEmail || !inviteName
                  ? 'bg-blue-300 cursor-not-allowed'
                  : 'bg-blue-600 hover:bg-blue-700'
              "
              @click="submitInvite"
            >
              {{ inviting ? 'Sending…' : 'Send invite' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>

    <!-- ── Deactivate confirm ──────────────────────────────────────────────── -->
    <Transition name="modal">
      <div
        v-if="deactivateTarget"
        class="fixed inset-0 z-40 flex items-center justify-center bg-black/40"
        @click.self="deactivateTarget = null"
      >
        <div
          class="bg-white rounded-2xl shadow-xl w-full max-w-sm mx-4 overflow-hidden"
          @click.stop
        >
          <div class="p-6">
            <div class="w-10 h-10 rounded-full bg-amber-100 flex items-center justify-center mb-4">
              <span class="w-5 h-5 flex items-center text-amber-600" v-html="SVG.block"></span>
            </div>
            <h2 class="font-semibold text-gray-900 mb-1">Deactivate user?</h2>
            <p class="text-sm text-gray-500">
              <strong class="text-gray-700">{{ deactivateTarget.full_name }}</strong> will lose
              access immediately. You can reactivate them later.
            </p>
          </div>
          <div class="px-6 pb-5 flex justify-end gap-2">
            <button
              class="px-4 py-2 rounded-lg text-sm text-gray-600 hover:bg-gray-100 transition-colors"
              @click="deactivateTarget = null"
            >
              Cancel
            </button>
            <button
              :disabled="deactivating"
              class="px-4 py-2 rounded-lg text-sm font-medium text-white transition-colors"
              :class="
                deactivating ? 'bg-amber-300 cursor-not-allowed' : 'bg-amber-500 hover:bg-amber-600'
              "
              @click="confirmDeactivate"
            >
              {{ deactivating ? 'Deactivating…' : 'Deactivate' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>

    <!-- ── Two-step sign-in reset ──────────────────────────────────────────── -->
    <Transition name="modal">
      <div
        v-if="resetTarget"
        class="fixed inset-0 z-40 flex items-center justify-center bg-black/40"
        @click.self="resetTarget = null"
        @keydown.esc="resetTarget = null"
      >
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="reset-title"
          class="bg-white rounded-2xl shadow-xl w-full max-w-sm mx-4 overflow-hidden"
          @click.stop
        >
          <div class="p-6">
            <h2 id="reset-title" class="font-semibold text-gray-900 mb-1">
              Reset two-step sign-in?
            </h2>
            <p class="text-sm text-gray-600">
              Do this when <strong class="text-gray-700">{{ resetTarget.full_name }}</strong> has
              lost both the phone and the recovery codes. Check first that the request really comes
              from them. They are signed out everywhere and get an e-mail about it.
              <template v-if="resetTarget.role === 'admin' || resetTarget.role === 'editor'"
                >They set up a new app at their next sign-in.</template
              >
            </p>
          </div>
          <div class="px-6 pb-5 flex justify-end gap-2">
            <button
              ref="resetCancel"
              class="px-4 py-2 rounded-lg text-sm text-gray-600 hover:bg-gray-100 transition-colors"
              @click="resetTarget = null"
            >
              Cancel
            </button>
            <button
              :disabled="resetting"
              class="px-4 py-2 rounded-lg text-sm font-medium text-white transition-colors"
              :class="resetting ? 'bg-red-300 cursor-not-allowed' : 'bg-red-600 hover:bg-red-700'"
              @click="confirmReset"
            >
              {{ resetting ? 'Resetting…' : 'Reset' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>

    <!-- ── Delete confirm ─────────────────────────────────────────────────── -->
    <Transition name="modal">
      <div
        v-if="delTarget"
        class="fixed inset-0 z-40 flex items-center justify-center bg-black/40"
        @click.self="delTarget = null"
      >
        <div
          class="bg-white rounded-2xl shadow-xl w-full max-w-sm mx-4 overflow-hidden"
          @click.stop
        >
          <div class="p-6">
            <div class="w-10 h-10 rounded-full bg-red-100 flex items-center justify-center mb-4">
              <span class="w-5 h-5 flex items-center text-red-500" v-html="SVG.delete"></span>
            </div>
            <h2 class="font-semibold text-gray-900 mb-1">Delete user?</h2>
            <p class="text-sm text-gray-500">
              <strong class="text-gray-700">{{ delTarget.full_name }}</strong> ({{
                delTarget.email
              }}) can’t sign in again, and what we store about them goes for good: the address,
              sign-ins, progress and notifications. Tutorials they wrote stay, with their name.
            </p>
          </div>
          <div class="px-6 pb-5 flex justify-end gap-2">
            <button
              class="px-4 py-2 rounded-lg text-sm text-gray-600 hover:bg-gray-100 transition-colors"
              @click="delTarget = null"
            >
              Cancel
            </button>
            <button
              :disabled="deleting"
              class="px-4 py-2 rounded-lg text-sm font-medium text-white transition-colors"
              :class="deleting ? 'bg-red-300 cursor-not-allowed' : 'bg-red-600 hover:bg-red-700'"
              @click="confirmDelete"
            >
              {{ deleting ? 'Deleting…' : 'Delete' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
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
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s;
}
.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}
.pop-enter-active {
  transition:
    opacity 0.1s,
    transform 0.1s;
}
.pop-leave-active {
  transition: opacity 0.08s;
}
.pop-enter-from {
  opacity: 0;
  transform: translateY(-4px) scale(0.97);
}
.pop-leave-to {
  opacity: 0;
}
</style>
