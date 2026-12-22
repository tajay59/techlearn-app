<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const navSections = [
  {
    label: 'OVERVIEW',
    items: [
      { to: '/admin', label: 'Dashboard', icon: 'mdi-view-dashboard-outline' },
      { to: '/admin/analytics', label: 'Analytics', icon: 'mdi-chart-bar' },
    ],
  },
  {
    label: 'CONTENT',
    items: [
      { to: '/admin/tutorials', label: 'Tutorials', icon: 'mdi-file-document-outline' },
      { to: '/admin/assets', label: 'Asset library', icon: 'mdi-image-multiple-outline' },
      { to: '/admin/products', label: 'Products', icon: 'mdi-package-variant-closed' },
    ],
  },
  {
    label: 'PEOPLE',
    items: [
      { to: '/admin/users', label: 'Users', icon: 'mdi-account-group-outline' },
      { to: '/admin/audit', label: 'Audit log', icon: 'mdi-history' },
    ],
  },
  {
    label: 'PLATFORM',
    items: [
      { to: '/admin/mqtt', label: 'MQTT brokers', icon: 'mdi-access-point', dot: true },
      { to: '/admin/theme', label: 'Theme', icon: 'mdi-palette-outline' },
      { to: '/admin/settings', label: 'Settings', icon: 'mdi-cog-outline' },
    ],
  },
]

const userInitials = computed(() =>
  (auth.user?.full_name ?? auth.user?.username ?? 'A').slice(0, 2).toUpperCase(),
)

async function handleLogout() {
  await auth.logout()
  router.push('/login')
}
</script>

<template>
  <VApp>
    <VLayout>
      <VNavigationDrawer
        expand-on-hover
        permanent
        rail
        :width="220"
        :rail-width="56"
        color="white"
        border="e"
      >
        <!-- Logo / header -->
        <VList>
          <VListItem nav>
            <template #prepend>
              <div class="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center shrink-0">
                <span class="text-white text-[12px] font-bold select-none">T</span>
              </div>
            </template>
            <template #title>
              <span class="text-sm font-bold text-gray-900 leading-none">techlearn</span>
            </template>
            <template #subtitle>
              <span class="text-[10px] text-gray-400 tracking-wider">ADMIN</span>
            </template>
          </VListItem>
        </VList>

        <VDivider />

        <!-- Nav sections -->
        <VList density="compact" nav>
          <template v-for="section in navSections" :key="section.label">
            <VListSubheader class="text-[9px] font-semibold tracking-widest">
              {{ section.label }}
            </VListSubheader>

            <VListItem
              v-for="item in section.items"
              :key="item.to"
              :to="item.to"
              :prepend-icon="item.icon"
              :title="item.label"
              :active="route.path === item.to"
              color="primary"
              rounded="lg"
              nav
            >
              <template v-if="item.dot" #append>
                <VBadge dot color="var(--st-info)" inline />
              </template>
            </VListItem>
          </template>
        </VList>

        <template #append>
          <VDivider />
          <VList density="compact" nav class="py-2">
            <VListItem
              nav
              :title="auth.user?.full_name ?? auth.user?.username ?? ''"
              :subtitle="auth.user?.email ?? ''"
            >
              <template #prepend>
                <VAvatar
                  size="28"
                  color="var(--brand-primary)"
                  class="text-white text-[11px] font-bold"
                >
                  {{ userInitials }}
                </VAvatar>
              </template>
              <template #append>
                <VTooltip location="end" text="Logout">
                  <template #activator="{ props }">
                    <VBtn
                      v-bind="props"
                      icon="mdi-logout-variant"
                      variant="text"
                      size="small"
                      color="var(--b-muted)"
                      @click="handleLogout"
                    />
                  </template>
                </VTooltip>
              </template>
            </VListItem>
          </VList>
        </template>
      </VNavigationDrawer>

      <VMain>
        <slot />
      </VMain>
    </VLayout>
  </VApp>
</template>
