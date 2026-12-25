<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import { countOf } from '@/utils/paging'
import AdminLayout from '@/components/admin/AdminLayout.vue'
import LocksPanel from '@/components/admin/LocksPanel.vue'
import StatRow from '@/components/admin/StatRow.vue'

interface Stats {
  total_users: number
  total_tutorials: number
  published_tutorials: number
  total_assets: number
}

const stats = ref<Stats | null>(null)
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
    /* the numbers stay dashes */
  }
})

const navItems = [
  { to: '/admin/analytics', label: 'Analytics', icon: 'bar-chart-outline' },
  { to: '/admin/tutorials', label: 'Tutorials', icon: 'article-outline' },
  { to: '/admin/assets', label: 'Asset library', icon: 'perm-media-outline' },
  { to: '/admin/products', label: 'Products', icon: 'inventory-2-outline' },
  { to: '/admin/users', label: 'Users', icon: 'group-outline' },
  { to: '/admin/theme', label: 'Theme', icon: 'palette-outline' },
  { to: '/admin/settings', label: 'Settings', icon: 'settings-outline' },
]

const statCards = computed(() => [
  { label: 'Total Users', value: stats.value?.total_users },
  { label: 'All Tutorials', value: stats.value?.total_tutorials },
  { label: 'Published', value: stats.value?.published_tutorials },
  { label: 'Assets', value: stats.value?.total_assets },
])
</script>

<template>
  <AdminLayout title="Platform Overview">
    <StatRow :items="statCards" />

    <h2 class="display mb-3 mt-9 text-[17px] font-semibold">Quick actions</h2>
    <ul class="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">
      <li v-for="item in navItems" :key="item.to">
        <RouterLink :to="item.to" class="btn w-full !justify-start !gap-2.5 !py-2.5">
          <AppIcon :icon="item.icon" size="19" class="text-b-muted" />
          {{ item.label }}
        </RouterLink>
      </li>
    </ul>

    <h2 class="display mb-3 mt-9 text-[17px] font-semibold">Active Builder Locks</h2>
    <LocksPanel />
  </AdminLayout>
</template>
