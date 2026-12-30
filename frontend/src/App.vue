<script setup lang="ts">
import { computed, defineAsyncComponent } from 'vue'
import { RouterView, useRoute } from 'vue-router'
import { confirmUsed } from './composables/useConfirm'
import { toastsUsed } from './composables/useToast'
import NewVersionBar from './components/NewVersionBar.vue'

// Both use Vuetify, and load with the first page that needs them
const ToastHost = defineAsyncComponent(() => import('./components/shared/ToastHost.vue'))
const ConfirmHost = defineAsyncComponent(() => import('./components/shared/ConfirmHost.vue'))

const route = useRoute()

// Auth pages take over the full viewport — no header
const AUTH_ROUTES = new Set(['/login', '/register', '/forgot-password', '/reset-password'])
const showHeader = computed(() => !AUTH_ROUTES.has(route.path))

// Reader pages load in onMounted, so a link from one tutorial or series to
// another (the series bar's previous and next) must mount a fresh page.
// Other pages keep their instance: the builder and the series editor replace
// `/new` with the saved ID without reloading.
const REMOUNT_ON_PATH = new Set(['/tutorial/[slug]', '/series/[slug]'])
const viewKey = computed(() => (REMOUNT_ON_PATH.has(String(route.name)) ? route.path : undefined))
</script>

<template>
  <ToastHost v-if="toastsUsed" />
  <ConfirmHost v-if="confirmUsed" />
  <NewVersionBar />
  <!-- <AppHeader v-if="showHeader" /> -->
  <main :class="showHeader ? 'app-main' : ''">
    <RouterView v-slot="{ Component }">
      <component :is="Component" :key="viewKey" />
    </RouterView>
  </main>
</template>

<style>
.app-main {
  min-height: calc(100vh - 57px);
}
</style>
