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
          <AppIcon
            icon="search-outline"
            size="16"
            class="text-gray-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none"
          />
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
          <AppIcon icon="add-outline" size="16" />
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
          <AppIcon
            :icon="toast.type === 'ok' ? 'check-circle-outline' : 'error-outline'"
            size="16"
          />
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
            <AppIcon
              icon="progress-activity-outline"
              size="32"
              class="text-gray-300 animate-spin mb-2"
            />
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
                    <AppIcon icon="chevron-right-outline" size="14" class="text-blue-400" />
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
                      <AppIcon icon="more-horiz-outline" size="16" />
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
          <AppIcon
            icon="progress-activity-outline"
            size="14"
            v-if="savingRole && roleTarget.role !== r"
            class="ml-auto text-gray-300 animate-spin"
          />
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
              <AppIcon icon="block-outline" size="20" class="text-amber-600" />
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
              <AppIcon icon="delete-outline" size="20" class="text-red-500" />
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
