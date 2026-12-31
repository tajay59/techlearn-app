<script setup lang="ts">
// The frame of every admin page: the navigation, the page's title, and its
// actions at the top right (design brief 6). Below 960 px the navigation is a menu.
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import SiteLogo from '@/components/SiteLogo.vue'

defineProps<{ title: string }>()

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const navSections = [
  {
    label: 'Overview',
    items: [
      { to: '/admin', label: 'Dashboard', icon: 'dashboard_outline' },
      { to: '/admin/analytics', label: 'Analytics', icon: 'bar_chart' },
    ],
  },
  {
    label: 'Content',
    items: [
      { to: '/admin/tutorials', label: 'Tutorials', icon: 'article_outline' },
      { to: '/admin/assets', label: 'Asset library', icon: 'photo_library_outline' },
      { to: '/admin/products', label: 'Products', icon: 'inventory_2_outline' },
    ],
  },
  {
    label: 'People',
    items: [
      { to: '/admin/users', label: 'Users', icon: 'group_outline' },
      { to: '/admin/audit', label: 'Audit log', icon: 'history' },
    ],
  },
  {
    label: 'Platform',
    items: [
      { to: '/admin/mqtt', label: 'MQTT brokers', icon: 'sensors' },
      { to: '/admin/theme', label: 'Theme', icon: 'palette_outline' },
      { to: '/admin/settings', label: 'Settings', icon: 'settings_outline' },
    ],
  },
]

const name = computed(() => auth.user?.full_name ?? auth.user?.username ?? '')

const showMenu = ref(false)
const menuButton = ref<HTMLButtonElement | null>(null)
watch(() => route.fullPath, closeMenu)
function closeMenu() {
  showMenu.value = false
}
function escapeMenu() {
  if (!showMenu.value) return
  closeMenu()
  menuButton.value?.focus()
}

async function handleLogout() {
  await auth.logout()
  router.push('/login')
}
</script>

<template>
  <div class="admin min-h-screen bg-b-surface text-b-ink md:grid">
    <div
      class="admin-side z-30 border-b-border bg-b-card max-md:sticky max-md:top-0 max-md:border-b md:sticky md:top-0 md:flex md:h-screen md:flex-col md:border-r"
      @keydown.esc="escapeMenu"
    >
      <div class="flex h-14 shrink-0 items-center gap-2 px-4 md:justify-center lg:justify-start">
        <RouterLink to="/" aria-label="techlearn home page" class="flex rounded-brand">
          <SiteLogo :word="false" />
        </RouterLink>
        <span class="display text-[15px] font-semibold md:hidden lg:inline">Admin</span>
        <button
          ref="menuButton"
          type="button"
          class="btn-icon ml-auto !size-10 md:hidden"
          :aria-label="showMenu ? 'Close menu' : 'Menu'"
          :aria-expanded="showMenu"
          aria-controls="admin-menu"
          @click="showMenu = !showMenu"
        >
          <AppIcon :icon="showMenu ? 'close' : 'menu'" size="22" />
        </button>
      </div>

      <div
        id="admin-menu"
        class="min-h-0 flex-1 flex-col overflow-y-auto border-b-border px-3 pb-3 max-md:max-h-[calc(100dvh-56px)] max-md:border-t md:flex"
        :class="showMenu ? 'flex' : 'max-md:hidden'"
      >
        <nav aria-label="Admin" class="flex-1">
          <div
            v-for="section in navSections"
            :key="section.label"
            class="border-b-border pt-3 md:max-lg:border-t md:max-lg:py-2 md:max-lg:first:border-t-0 md:max-lg:first:pt-0"
          >
            <p class="kicker px-2.5 pb-1.5 md:max-lg:sr-only">{{ section.label }}</p>
            <ul>
              <li v-for="item in section.items" :key="item.to">
                <RouterLink
                  :to="item.to"
                  class="admin-link"
                  :title="item.label"
                  active-class=""
                  exact-active-class=""
                  :aria-current="route.path === item.to ? 'page' : undefined"
                >
                  <AppIcon :icon="item.icon" size="19" />
                  <span class="md:max-lg:sr-only">{{ item.label }}</span>
                </RouterLink>
              </li>
            </ul>
          </div>
        </nav>

        <div
          class="mt-3 flex items-center gap-2 border-t border-b-border pt-3 md:max-lg:justify-center"
        >
          <div class="min-w-0 flex-1 px-2.5 md:max-lg:hidden">
            <p class="truncate text-[13px] font-medium">{{ name }}</p>
            <p class="truncate text-[12px] text-b-muted">{{ auth.user?.email }}</p>
          </div>
          <button
            type="button"
            class="btn-icon"
            aria-label="Sign out"
            title="Sign out"
            @click="handleLogout"
          >
            <AppIcon icon="logout" size="18" />
          </button>
        </div>
      </div>
    </div>

    <div class="flex min-w-0 flex-col">
      <header
        class="z-20 flex min-h-[72px] flex-wrap items-center gap-x-4 gap-y-3 bg-b-surface px-4 pb-3 pt-5 sm:px-6 md:sticky md:top-0 lg:px-8"
      >
        <div class="mr-auto min-w-0">
          <h1 class="display text-2xl font-semibold leading-7">{{ title }}</h1>
          <slot name="meta" />
        </div>
        <slot name="actions" />
      </header>
      <div class="min-w-0 flex-1 px-4 pb-12 pt-3 sm:px-6 lg:px-8">
        <slot />
      </div>
    </div>
  </div>
</template>

<style scoped>
@media (min-width: 960px) {
  .admin {
    grid-template-columns: 64px minmax(0, 1fr);
  }
}
@media (min-width: 1280px) {
  .admin {
    grid-template-columns: 220px minmax(0, 1fr);
  }
}
.admin-link {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 36px;
  padding: 0 10px;
  border-radius: var(--brand-radius);
  color: var(--b-ink-2);
  font-size: 13.5px;
  text-decoration: none;
  transition:
    background-color 120ms ease-out,
    color 120ms ease-out;
}
.admin-link:hover {
  background: var(--b-surface-2);
  color: var(--b-ink);
}
.admin-link[aria-current] {
  background: color-mix(in srgb, var(--brand-primary) 9%, transparent);
  color: var(--brand-primary);
  font-weight: 600;
}
@media (max-width: 959.98px) {
  .admin-link {
    min-height: 44px;
    font-size: 15px;
  }
}
</style>
