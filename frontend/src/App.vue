<script setup lang="ts">
import { computed } from 'vue'
import { RouterView, useRoute } from 'vue-router'
import Toast from 'primevue/toast'

const route = useRoute()

// Auth pages take over the full viewport — no header
const AUTH_ROUTES = new Set(['/login', '/register', '/forgot-password', '/reset-password'])
const showHeader = computed(() => !AUTH_ROUTES.has(route.path))
</script>

<template>
  <Toast />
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
