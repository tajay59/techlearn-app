<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import api from '@/composables/useApi'
import { allPages } from '@/utils/paging'
import { useConfirm } from '@/composables/useConfirm'
import { useToast } from '@/composables/useToast'
import AdminDialog from '@/components/admin/AdminDialog.vue'
import AdminLayout from '@/components/admin/AdminLayout.vue'
import DataTable from '@/components/admin/DataTable.vue'
import StatusDot from '@/components/shared/StatusDot.vue'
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
const roleFilter = ref<'all' | 'pending' | User['role']>('all')
const toast = useToast()
const confirm = useConfirm()
const savingRole = ref(false)

// Invite modal
const showInvite = ref(false)
const inviteEmail = ref('')
const inviteName = ref('')
const inviteRole = ref<User['role']>('student')
const inviting = ref(false)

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
  if (roleFilter.value === 'pending') list = list.filter(u => u.invite_status === 'pending')
  else if (roleFilter.value !== 'all') list = list.filter(u => u.role === roleFilter.value)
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
  toast.add({ severity: type === 'ok' ? 'success' : 'error', summary: msg, life: 3500 })
}

// ── Initials avatar ────────────────────────────────────────────────────────

function initials(name: string): string {
  const parts = name.trim().split(/\s+/)
  if (parts.length >= 2) return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
  return name.slice(0, 2).toUpperCase()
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

// ── Role ───────────────────────────────────────────────────────────

async function setRole(user: User, newRole: User['role']) {
  if (user.role === newRole) return
  savingRole.value = true
  try {
    const res = await api.put(`/users/${user.id}`, { role: newRole })
    replace(user.id, res.data)
    showToast('Role updated', 'ok')
  } catch {
    showToast('Update failed', 'err')
  } finally {
    savingRole.value = false
  }
}

function replace(id: string, change: Partial<User>) {
  users.value = users.value.map(u => (u.id === id ? { ...u, ...change } : u))
}

// ── Deactivate ─────────────────────────────────────────────────────────────

async function deactivate(user: User) {
  const yes = await confirm({
    title: 'Deactivate user?',
    message: `${user.full_name} will lose access immediately. You can reactivate them later.`,
    accept: 'Deactivate',
    danger: true,
  })
  if (!yes) return
  try {
    const res = await api.put(`/users/${user.id}`, { is_active: false })
    replace(user.id, res.data)
    showToast('User deactivated', 'ok')
  } catch {
    showToast('Failed to deactivate', 'err')
  }
}

// ── Two-step sign-in reset ─────────────────────────────────────────────────

/** Whether this person must have a second factor and has none yet (ADR-0031). */
function lacksSecondFactor(user: User): boolean {
  return !user.second_factor && (user.role === 'admin' || user.role === 'editor')
}

async function resetSecondFactor(user: User) {
  const must = user.role === 'admin' || user.role === 'editor'
  const yes = await confirm({
    title: 'Reset two-step sign-in?',
    message:
      `Do this when ${user.full_name} has lost both the phone and the recovery codes. ` +
      'Check first that the request really comes from them. ' +
      'They are signed out everywhere and get an e-mail about it.' +
      (must ? ' They set up a new app at their next sign-in.' : ''),
    accept: 'Reset',
    danger: true,
  })
  if (!yes) return
  try {
    await api.post('/auth/second-factor/reset', { user_id: user.id })
    replace(user.id, { second_factor: false })
    showToast('Two-step sign-in reset', 'ok')
  } catch (err) {
    showToast(errorText(err, 'Reset failed'), 'err')
  }
}

// ── Delete ─────────────────────────────────────────────────────────────────

async function remove(user: User) {
  const yes = await confirm({
    title: 'Delete user?',
    message: `${user.full_name} (${user.email}) can’t sign in again, and what we store about them goes for good: the address, sign-ins, progress and notifications. Tutorials they wrote stay, with their name.`,
    accept: 'Delete',
    danger: true,
  })
  if (!yes) return
  try {
    await api.delete(`/users/${user.id}`)
    users.value = users.value.filter(u => u.id !== user.id)
    showToast('User deleted', 'ok')
  } catch {
    showToast('Delete failed', 'err')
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
const FILTERS = ['all', 'admin', 'editor', 'author', 'student'] as const

const columns = [
  { key: 'user', label: 'User', class: 'w-full' },
  { key: 'role', label: 'Role' },
  { key: 'status', label: 'Status' },
  { key: 'factor', label: 'Two-step', class: 'whitespace-nowrap' },
  { key: 'seen', label: 'Last seen', class: 'whitespace-nowrap', wide: true },
  { key: 'actions', label: 'Actions', quiet: true, class: 'sm:text-right' },
]

/** What can be done with this person: the ··· menu. */
function actionsFor(user: User) {
  const self = user.id === auth.user?.id
  return [
    ...(user.is_active && user.invite_status !== 'pending'
      ? [{ label: 'Deactivate', run: deactivate }]
      : []),
    ...(user.second_factor && !self
      ? [{ label: 'Reset two-step sign-in', run: resetSecondFactor }]
      : []),
    ...(!self ? [{ label: 'Delete', run: remove, danger: true }] : []),
  ]
}

function statusOf(user: User) {
  if (user.invite_status === 'pending') return { text: 'pending', tone: 'warn' as const }
  if (user.is_active) return { text: 'active', tone: 'ok' as const }
  return { text: 'inactive', tone: 'off' as const }
}
</script>

<template>
  <AdminLayout title="Users &amp; roles">
    <template #actions>
      <button type="button" class="btn btn-primary" @click="openInvite">
        <AppIcon icon="add-outline" size="17" /> Invite
      </button>
    </template>

    <div class="mb-3 flex flex-wrap items-center gap-x-4 gap-y-3">
      <div class="-mx-1 flex max-w-full gap-1 overflow-x-auto p-1" role="group" aria-label="Role">
        <button
          v-for="f in FILTERS"
          :key="f"
          type="button"
          class="pick"
          :aria-pressed="roleFilter === f"
          @click="roleFilter = f"
        >
          {{ f }} <span v-if="f !== 'all' && !loading" class="count">{{ counts[f] }}</span>
        </button>
        <button
          v-if="counts.pending"
          type="button"
          class="pick"
          :aria-pressed="roleFilter === 'pending'"
          @click="roleFilter = 'pending'"
        >
          invited, pending <span class="count">{{ counts.pending }}</span>
        </button>
      </div>
      <div class="relative w-full sm:ml-auto sm:w-60">
        <AppIcon
          icon="search-outline"
          size="17"
          class="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-b-muted"
        />
        <input
          v-model="search"
          type="search"
          aria-label="Search users"
          placeholder="search users…"
          class="field !pl-9"
        />
      </div>
    </div>

    <DataTable label="Users" :columns="columns" :rows="filtered" row-key="id" :loading="loading">
      <template #empty>No users found</template>
      <template #cell-user="{ row }">
        <div class="flex items-center gap-3">
          <span
            class="grid size-8 shrink-0 place-items-center rounded-full bg-b-surface2 text-[12px] font-semibold text-b-ink2"
            aria-hidden="true"
            >{{ initials(row.full_name) }}</span
          >
          <div class="min-w-0">
            <p class="font-medium">{{ row.full_name }}</p>
            <p class="text-[13px] text-b-muted break-all">{{ row.email }}</p>
          </div>
        </div>
      </template>
      <template #cell-role="{ row }">
        <VMenu location="bottom start">
          <template #activator="{ props: menu }">
            <button
              type="button"
              class="btn btn-sm"
              v-bind="menu"
              :aria-label="`Role of ${row.full_name}: ${row.role}`"
              :disabled="savingRole"
            >
              {{ row.role }}
              <AppIcon icon="expand-more" size="16" class="text-b-muted" />
            </button>
          </template>
          <VList role="menu" aria-label="Change role" density="compact" class="min-w-36">
            <VListItem
              v-for="r in ROLES"
              :key="r"
              role="menuitemradio"
              :aria-checked="row.role === r"
              :active="row.role === r"
              color="primary"
              @click="setRole(row, r)"
            >
              <span class="flex items-center gap-2 text-[14px]">
                {{ r }}
                <AppIcon v-if="row.role === r" icon="check" size="16" class="ml-auto" />
              </span>
            </VListItem>
          </VList>
        </VMenu>
      </template>
      <template #cell-status="{ row }">
        <StatusDot v-bind="statusOf(row)" />
      </template>
      <template #cell-factor="{ row }">
        <span class="mr-1.5 text-b-muted sm:hidden">Two-step</span>
        <span :class="lacksSecondFactor(row) ? 'font-medium text-st-warning' : 'text-b-ink2'">{{
          row.second_factor ? 'on' : lacksSecondFactor(row) ? 'not set up' : 'off'
        }}</span>
      </template>
      <template #cell-seen="{ row }">
        <span class="font-mono text-[12px] text-b-muted">{{
          row.invite_status === 'pending' ? 'invited' : fmtAge(row.last_login)
        }}</span>
      </template>
      <template #cell-actions="{ row }">
        <VMenu v-if="actionsFor(row).length" location="bottom end">
          <template #activator="{ props: menu }">
            <button
              type="button"
              class="btn-icon max-sm:-mr-2"
              v-bind="menu"
              :aria-label="`Actions for ${row.full_name}`"
            >
              <AppIcon icon="more-horiz-outline" size="18" />
            </button>
          </template>
          <VList role="menu" :aria-label="`Actions for ${row.full_name}`" density="compact">
            <VListItem
              v-for="act in actionsFor(row)"
              :key="act.label"
              role="menuitem"
              @click="act.run(row)"
            >
              <span class="text-[14px]" :class="act.danger && 'text-st-danger'">{{
                act.label
              }}</span>
            </VListItem>
          </VList>
        </VMenu>
      </template>
    </DataTable>

    <AdminDialog
      v-model="showInvite"
      title="Invite a user"
      note="They'll receive an email to set their password."
      width="440"
    >
      <form id="invite" class="space-y-4" @submit.prevent="submitInvite">
        <div>
          <label class="field-label" for="invite-name">Full name</label>
          <input
            id="invite-name"
            v-model="inviteName"
            type="text"
            autocomplete="off"
            placeholder="Jane Smith"
            class="field"
          />
        </div>
        <div>
          <label class="field-label" for="invite-email">Email address</label>
          <input
            id="invite-email"
            v-model="inviteEmail"
            type="email"
            autocomplete="off"
            placeholder="jane@example.com"
            class="field"
          />
        </div>
        <div role="group" aria-labelledby="invite-role">
          <p id="invite-role" class="field-label">Role</p>
          <div class="flex flex-wrap gap-1 rounded-brand bg-b-surface2 p-1">
            <button
              v-for="r in ROLES"
              :key="r"
              type="button"
              class="pick flex-1 justify-center"
              :aria-pressed="inviteRole === r"
              @click="inviteRole = r"
            >
              {{ r }}
            </button>
          </div>
        </div>
      </form>
      <template #actions>
        <button type="button" class="btn" @click="showInvite = false">Cancel</button>
        <button
          type="submit"
          form="invite"
          class="btn btn-primary"
          :disabled="inviting || !inviteEmail || !inviteName"
        >
          {{ inviting ? 'Sending…' : 'Send invite' }}
        </button>
      </template>
    </AdminDialog>
  </AdminLayout>
</template>
