<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { Icon } from '@iconify/vue'

const router = useRouter()
const auth   = useAuthStore()

const searchQuery = ref('')
const showSearch  = ref(false)

function openSearch() {
  if (searchQuery.value.trim())
    router.push({ path: '/search', query: { q: searchQuery.value.trim() } })
  else
    showSearch.value = !showSearch.value
}

function onKey(e: KeyboardEvent) {
  if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
    e.preventDefault()
    showSearch.value = true
  }
  if (e.key === 'Escape') showSearch.value = false
}

onMounted(() => window.addEventListener('keydown', onKey))
onUnmounted(() => window.removeEventListener('keydown', onKey))

async function handleLogout() {
  await auth.logout()
  router.push('/login')
}
</script>

<template>
  <header class="sticky top-0 z-40 bg-b-card border-b border-b-border">
    <div class="max-w-content mx-auto px-7 h-12 flex items-center gap-7">

      <!-- Logo -->
      <RouterLink to="/" class="flex items-center gap-2.5 shrink-0 no-underline">
        <svg width="22" height="22" viewBox="0 0 22 22">
          <rect x="1" y="1" width="20" height="20" rx="4" :style="{ fill: 'var(--brand-primary)' }" />
          <path d="M6 11 L10 15 L16 7" fill="none" stroke="white" stroke-width="2"
                stroke-linecap="round" stroke-linejoin="round" />
        </svg>
        <span class="display font-semibold text-[15px] tracking-tight text-b-ink">techlearn</span>
        <span class="ml-1 px-1.5 py-px rounded-sm bg-b-surface2 font-mono text-[10px] text-b-muted tracking-wider">v3.2.0</span>
      </RouterLink>

      <!-- Nav links — RouterLink handles active state automatically -->
      <nav class="flex gap-0.5 text-[13px]">
        <RouterLink to="/"       class="site-nav-link" active-class="site-nav-link--active">Home</RouterLink>
        <RouterLink to="/learn"  class="site-nav-link" active-class="site-nav-link--active">Learn</RouterLink>
        <RouterLink to="/shop"   class="site-nav-link" active-class="site-nav-link--active">Shop</RouterLink>
        <RouterLink to="/search" class="site-nav-link" active-class="site-nav-link--active">Reference</RouterLink>
        <span class="site-nav-link site-nav-link--disabled">Changelog</span>
      </nav>

      <div class="flex-1" />

      <!-- Search trigger -->
      <button
        class="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-b-border bg-b-surface font-mono text-[11px] text-b-faint hover:border-b-border2 hover:text-b-muted transition-colors"
        @click="openSearch"
      >
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
        </svg>
        search the platform…
        <kbd class="px-1 py-px rounded border border-b-border bg-b-card text-[9.5px]">⌘K</kbd>
      </button>

      <!-- Auth -->
      <template v-if="auth.isAuthenticated">
        <RouterLink
          v-if="auth.role === 'admin' || auth.role === 'editor'"
          to="/admin"
          class="px-3 py-1.5 rounded-brand border border-b-border text-[12.5px] font-medium text-b-ink2 hover:bg-b-surface2 transition-colors no-underline"
        >Admin</RouterLink>
        <RouterLink
          to="/dashboard"
          class="px-3 py-1.5 rounded-brand border border-b-border text-[12.5px] font-medium text-b-ink2 hover:bg-b-surface2 transition-colors no-underline"
        >Dashboard</RouterLink>
        <button
          class="w-8 h-8 flex items-center justify-center rounded-lg text-b-muted hover:text-red-500 hover:bg-red-50 transition-colors border border-transparent hover:border-red-100"
          title="Logout"
          @click="handleLogout"
        >
          <Icon icon="material-symbols:logout-rounded" width="18" height="18" />
        </button>
      </template>
      <template v-else>
        <RouterLink
          to="/login"
          class="w-8 h-8 flex items-center justify-center rounded-lg border border-b-border text-b-muted hover:text-b-ink hover:bg-b-surface2 transition-colors no-underline"
          title="Login"
        >
          <Icon icon="material-symbols:login-rounded" width="18" height="18" />
        </RouterLink>
        <RouterLink
          to="/register"
          class="w-8 h-8 flex items-center justify-center rounded-lg text-white no-underline"
          :style="{ background: 'var(--brand-primary)' }"
          title="Register"
        >
          <Icon icon="material-symbols:person-add-rounded" width="18" height="18" />
        </RouterLink>
      </template>
    </div>

    <!-- Inline search bar -->
    <div v-if="showSearch" class="bg-b-card border-t border-b-surface2 px-7 py-2.5">
      <div class="max-w-content mx-auto flex items-center gap-2.5">
        <svg width="14" height="14" class="text-b-faint shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
        </svg>
        <input
          v-model="searchQuery"
          type="text"
          placeholder="search tutorials, tracks, tags…"
          class="flex-1 bg-transparent border-none outline-none font-mono text-[13px] text-b-ink placeholder-b-faint"
          @keyup.enter="openSearch"
          @keyup.escape="showSearch = false"
        />
        <kbd
          class="px-1.5 py-px rounded border border-b-border bg-b-surface font-mono text-[10px] text-b-faint cursor-pointer"
          @click="showSearch = false"
        >esc</kbd>
      </div>
    </div>
  </header>
</template>

<style scoped>
.site-nav-link {
  padding: 6px 10px;
  border-radius: 6px;
  font-size: 13px;
  color: var(--color-muted, #6b7280);
  text-decoration: none;
  transition: color 0.15s, background 0.15s;
}
.site-nav-link:hover {
  color: var(--color-ink, #111827);
  background: var(--color-surface2, #f3f4f6);
}
.site-nav-link--active {
  font-weight: 600;
  color: var(--color-ink, #111827);
  background: transparent;
}
.site-nav-link--disabled {
  color: var(--color-faint, #9ca3af);
  cursor: default;
}
</style>
