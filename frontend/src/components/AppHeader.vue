<script setup lang="ts">
// Not mounted: SiteNav is the site header. Kept for its notification menu,
// which has no other home yet.
import { ref, watch, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useNotificationStore } from '@/stores/notifications'
import { Icon } from '@iconify/vue'

const auth = useAuthStore()
const notifs = useNotificationStore()

// Connect WebSocket when user is authenticated, disconnect on logout
watch(
  () => auth.isAuthenticated,
  async authed => {
    if (authed && auth.accessToken) {
      await notifs.load()
      await notifs.connect()
    } else {
      notifs.disconnect()
    }
  },
  { immediate: true },
)

onUnmounted(() => notifs.disconnect())

const router = useRouter()
const showDropdown = ref(false)
const toggleDropdown = () => {
  showDropdown.value = !showDropdown.value
}
const closeDropdown = () => {
  showDropdown.value = false
}
const fmtDate = (iso: string) =>
  new Date(iso).toLocaleString('en-GB', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })

async function handleLogout() {
  await auth.logout()
  router.push('/login')
}
</script>

<template>
  <header class="app-header">
    <nav class="header-nav">
      <RouterLink to="/" class="brand">TechLearn</RouterLink>

      <div class="nav-links">
        <RouterLink to="/">Home</RouterLink>
        <RouterLink to="/search">Search</RouterLink>
        <template v-if="auth.isAuthenticated">
          <RouterLink v-if="auth.hasRole('author', 'editor', 'admin')" to="/dashboard"
            >Dashboard</RouterLink
          >
          <RouterLink v-if="auth.hasRole('admin')" to="/admin">Admin</RouterLink>
        </template>
      </div>

      <div class="nav-actions">
        <template v-if="auth.isAuthenticated">
          <!-- Notification bell -->
          <div class="notif-wrapper" v-click-outside="closeDropdown">
            <button class="notif-btn" @click="toggleDropdown">
              <AppIcon icon="notifications" />
              <span v-if="notifs.unreadCount > 0" class="notif-badge">
                {{ notifs.unreadCount > 9 ? '9+' : notifs.unreadCount }}
              </span>
            </button>

            <!-- Dropdown -->
            <Transition name="dropdown">
              <div v-if="showDropdown" class="notif-dropdown">
                <div class="notif-header">
                  <span class="notif-title">Notifications</span>
                  <button
                    v-if="notifs.notifications.length"
                    class="notif-clear"
                    @click="notifs.markAllRead()"
                  >
                    Mark all read
                  </button>
                </div>
                <div class="notif-list">
                  <div v-if="!notifs.notifications.length" class="notif-empty">
                    <AppIcon icon="notifications_outline" />
                    <p>No notifications yet</p>
                  </div>
                  <div
                    v-for="n in notifs.notifications.slice(0, 10)"
                    :key="n.id"
                    class="notif-item"
                    :class="{ 'notif-unread': !n.read }"
                    @click="notifs.markRead(n.id)"
                  >
                    <AppIcon
                      :icon="
                        n.event === 'submitted'
                          ? 'pending'
                          : n.event === 'approved'
                            ? 'verified'
                            : n.event === 'published'
                              ? 'public'
                              : n.event === 'unpublished'
                                ? 'unpublished'
                                : 'notifications'
                      "
                      class="notif-event-icon"
                    />
                    <div class="notif-body">
                      <p class="notif-msg">{{ n.message }}</p>
                      <p class="notif-time">{{ fmtDate(n.created_at) }}</p>
                    </div>
                    <span v-if="!n.read" class="notif-dot" />
                  </div>
                </div>
              </div>
            </Transition>
          </div>

          <RouterLink to="/profile" class="nav-username">
            {{ auth.user?.username }}
          </RouterLink>
          <button class="btn-icon btn-logout" @click="handleLogout" title="Logout">
            <Icon icon="material-symbols:logout-rounded" width="20" height="20" />
          </button>
        </template>
        <template v-else>
          <RouterLink to="/login" class="btn-icon btn-secondary" title="Login">
            <Icon icon="material-symbols:login-rounded" width="20" height="20" />
          </RouterLink>
          <RouterLink to="/register" class="btn-icon btn-primary" title="Register">
            <Icon icon="material-symbols:person-add-rounded" width="20" height="20" />
          </RouterLink>
        </template>
      </div>
    </nav>
  </header>
</template>

<style scoped>
.app-header {
  background: var(--surface, #f8f9fa);
  border-bottom: 1px solid var(--color-border, #e5e7eb);
  position: sticky;
  top: 0;
  z-index: 100;
}
.header-nav {
  display: flex;
  align-items: center;
  gap: 1.5rem;
  max-width: 1200px;
  margin: 0 auto;
  padding: 0.75rem 1.5rem;
}
.brand {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--brand-primary);
  text-decoration: none;
  margin-right: auto;
}
.nav-links {
  display: flex;
  gap: 1.25rem;
}
.nav-links a,
.nav-username {
  color: var(--text-primary, #202124);
  text-decoration: none;
  font-size: 0.9rem;
}
.nav-links a:hover,
.nav-username:hover {
  color: var(--brand-primary);
}
.nav-actions {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

/* Bell button */
.notif-wrapper {
  position: relative;
}
.notif-btn {
  position: relative;
  width: 36px;
  height: 36px;
  border-radius: 8px;
  border: none;
  background: transparent;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary, #5f6368);
  transition: background 0.15s;
}
.notif-btn:hover {
  background: rgba(0, 0, 0, 0.06);
}
.notif-badge {
  position: absolute;
  top: 3px;
  right: 3px;
  min-width: 16px;
  height: 16px;
  border-radius: 8px;
  background: #ef4444;
  color: white;
  font-size: 10px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 3px;
}

/* Dropdown */
.notif-dropdown {
  position: absolute;
  top: calc(100% + 8px);
  right: 0;
  width: 320px;
  background: white;
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.12);
  overflow: hidden;
  z-index: 200;
}
.notif-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-bottom: 1px solid #f3f4f6;
}
.notif-title {
  font-size: 0.875rem;
  font-weight: 600;
  color: #111827;
}
.notif-clear {
  font-size: 0.75rem;
  color: #6b7280;
  background: none;
  border: none;
  cursor: pointer;
  padding: 0;
}
.notif-clear:hover {
  color: #111827;
}
.notif-list {
  max-height: 360px;
  overflow-y: auto;
}
.notif-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 32px 16px;
  color: #9ca3af;
  gap: 8px;
  font-size: 0.875rem;
}
.notif-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 12px 16px;
  cursor: pointer;
  transition: background 0.1s;
  border-bottom: 1px solid #f9fafb;
  position: relative;
}
.notif-item:hover {
  background: #f9fafb;
}
.notif-unread {
  background: #eff6ff;
}
.notif-unread:hover {
  background: #dbeafe;
}
.notif-event-icon {
  font-size: 18px;
  margin-top: 1px;
  shrink-0: 1;
}
.notif-body {
  flex: 1;
  min-width: 0;
}
.notif-msg {
  font-size: 0.8125rem;
  color: #374151;
  line-height: 1.4;
}
.notif-time {
  font-size: 0.6875rem;
  color: #9ca3af;
  margin-top: 2px;
}
.notif-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #3b82f6;
  margin-top: 5px;
  flex-shrink: 0;
}

/* Auth buttons */
.btn-icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  text-decoration: none;
  cursor: pointer;
  border: none;
  transition:
    background 0.15s,
    color 0.15s,
    opacity 0.15s;
  flex-shrink: 0;
}
.btn-primary {
  background: var(--brand-primary);
  color: white;
}
.btn-primary:hover {
  opacity: 0.9;
}
.btn-secondary {
  background: transparent;
  color: var(--text-primary, #202124);
  border: 1px solid #e5e7eb;
}
.btn-secondary:hover {
  background: #f3f4f6;
}
.btn-logout {
  background: transparent;
  color: #6b7280;
}
.btn-logout:hover {
  color: #ef4444;
  background: #fef2f2;
}

/* Dropdown animation */
.dropdown-enter-active,
.dropdown-leave-active {
  transition:
    opacity 0.15s,
    transform 0.15s;
}
.dropdown-enter-from,
.dropdown-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
</style>
