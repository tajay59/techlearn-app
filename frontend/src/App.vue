<script setup lang="ts">
import { computed, defineAsyncComponent } from 'vue'
import { RouterView, useRoute } from 'vue-router'
import { primeVueReady } from './plugins/extras'

// PrimeVue is loaded only for the pages that use it (plugins/extras.ts)
const Toast = defineAsyncComponent(() => import('primevue/toast'))

const route = useRoute()

// Auth pages take over the full viewport — no header
const AUTH_ROUTES = new Set(['/login', '/register', '/forgot-password', '/reset-password'])
const showHeader = computed(() => !AUTH_ROUTES.has(route.path))
</script>

<template>
  <Toast v-if="primeVueReady" />
  <!-- <AppHeader v-if="showHeader" /> -->
  <main :class="showHeader ? 'app-main' : ''">
    <RouterView />
  </main>
</template>

<style>
.app-main {
  min-height: calc(100vh - 57px);
}
</style>
