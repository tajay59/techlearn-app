<script setup lang="ts">
import { ref, watch, nextTick, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()

const route = useRoute()

const searchQuery = ref('')
const showSearch = ref(false)
const showMenu = ref(false) // below 960 px the links move into a menu
const searchInput = ref<HTMLInputElement | null>(null)
const menuButton = ref<HTMLButtonElement | null>(null)

async function openSearch() {
  showMenu.value = false
  showSearch.value = true
  await nextTick()
  searchInput.value?.focus()
}

function toggleSearch() {
  if (showSearch.value) showSearch.value = false
  else openSearch()
}

function toggleMenu() {
  showSearch.value = false
  showMenu.value = !showMenu.value
}

function submitSearch() {
  const q = searchQuery.value.trim()
  if (!q) return
  showSearch.value = false
  router.push({ path: '/search', query: { q } })
}

function onKey(e: KeyboardEvent) {
  if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
    e.preventDefault()
    openSearch()
  }
  if (e.key === 'Escape') {
    showSearch.value = false
    if (showMenu.value) {
      showMenu.value = false
      menuButton.value?.focus()
    }
  }
}

watch(
  () => route.fullPath,
  () => {
    showMenu.value = false
  },
)

onMounted(() => window.addEventListener('keydown', onKey))
onUnmounted(() => window.removeEventListener('keydown', onKey))

async function handleLogout() {
  await auth.logout()
  router.push('/login')
}
</script>

<template>
  <header class="sticky top-0 z-40 bg-b-card border-b border-b-border">
    <div
      class="max-w-content mx-auto px-4 sm:px-5 md:px-7 h-14 md:h-12 flex items-center gap-1 md:gap-5"
    >
      <!-- Logo -->
      <RouterLink to="/" class="flex items-center gap-2.5 min-h-6 shrink-0 no-underline">
        <svg width="22" height="22" viewBox="0 0 22 22">
          <rect
            x="1"
            y="1"
            width="20"
            height="20"
            rx="4"
            :style="{ fill: 'var(--brand-primary)' }"
          />
          <path
            d="M6 11 L10 15 L16 7"
            fill="none"
            stroke="white"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
        <span class="display font-semibold text-[15px] tracking-tight text-b-ink">techlearn</span>
      </RouterLink>

      <!-- Nav links — RouterLink handles active state automatically -->
      <nav class="max-md:hidden flex gap-0.5 text-[13px]" aria-label="Main">
        <RouterLink to="/" class="site-nav-link" active-class="site-nav-link--active"
          >Home</RouterLink
        >
        <RouterLink to="/learn" class="site-nav-link" active-class="site-nav-link--active"
          >Learn</RouterLink
        >
        <RouterLink to="/shop" class="site-nav-link" active-class="site-nav-link--active"
          >Shop</RouterLink
        >
        <RouterLink to="/search" class="site-nav-link" active-class="site-nav-link--active"
          >Reference</RouterLink
        >
      </nav>

      <div class="flex-1" />

      <!-- Search trigger -->
      <button
        class="max-md:hidden shrink-0 whitespace-nowrap flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-b-border bg-b-surface font-mono text-[11px] text-b-muted hover:border-b-border2 hover:text-b-ink transition-colors"
        :aria-expanded="showSearch"
        @click="toggleSearch"
      >
        <svg
          width="12"
          height="12"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <circle cx="11" cy="11" r="8" />
          <line x1="21" y1="21" x2="16.65" y2="16.65" />
        </svg>
        search the platform…
        <kbd class="px-1 py-px rounded border border-b-border bg-b-card text-[11px] leading-none"
          >⌘K</kbd
        >
      </button>

      <!-- Auth -->
      <div class="max-md:hidden flex items-center gap-2">
        <template v-if="auth.isAuthenticated">
          <RouterLink
            v-if="auth.role === 'admin' || auth.role === 'editor'"
            to="/admin"
            class="px-3 py-1.5 rounded-brand border border-b-border text-[12.5px] font-medium text-b-ink2 hover:bg-b-surface2 transition-colors no-underline"
            >Admin</RouterLink
          >
          <RouterLink
            to="/dashboard"
            class="px-3 py-1.5 rounded-brand border border-b-border text-[12.5px] font-medium text-b-ink2 hover:bg-b-surface2 transition-colors no-underline"
            >Dashboard</RouterLink
          >
          <button
            class="w-8 h-8 flex items-center justify-center rounded-lg text-b-muted hover:text-red-500 hover:bg-red-50 transition-colors border border-transparent hover:border-red-100"
            title="Sign out"
            aria-label="Sign out"
            @click="handleLogout"
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path d="M10 4H5v16h5M15 8l4 4-4 4M19 12H9" />
            </svg>
          </button>
        </template>
        <template v-else>
          <RouterLink
            to="/login"
            class="px-3 py-1.5 rounded-brand border border-b-border text-[12.5px] font-medium text-b-ink2 hover:bg-b-surface2 transition-colors no-underline whitespace-nowrap"
            >Sign in</RouterLink
          >
          <RouterLink
            to="/register"
            class="px-3 py-1.5 rounded-brand border border-transparent text-[12.5px] font-semibold text-white no-underline whitespace-nowrap"
            :style="{ background: 'var(--brand-primary)' }"
            >Sign up</RouterLink
          >
        </template>
      </div>

      <!-- Phone and tablet: search and menu -->
      <button
        type="button"
        class="site-nav-icon"
        aria-label="Search"
        :aria-expanded="showSearch"
        @click="toggleSearch"
      >
        <svg
          width="22"
          height="22"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <circle cx="11" cy="11" r="7" />
          <path d="m20 20-4-4" />
        </svg>
      </button>
      <button
        ref="menuButton"
        type="button"
        class="site-nav-icon -mr-2.5"
        :aria-label="showMenu ? 'Close menu' : 'Menu'"
        :aria-expanded="showMenu"
        aria-controls="site-menu"
        @click="toggleMenu"
      >
        <svg
          width="22"
          height="22"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path :d="showMenu ? 'M6 6l12 12M18 6L6 18' : 'M4 7h16M4 12h16M4 17h16'" />
        </svg>
      </button>
    </div>

    <!-- Phone and tablet menu -->
    <div
      v-if="showMenu"
      id="site-menu"
      class="md:hidden border-t border-b-border bg-b-card px-4 sm:px-5 pt-2 pb-5 max-h-[calc(100dvh-56px)] overflow-y-auto"
    >
      <nav class="flex flex-col" aria-label="Main">
        <RouterLink to="/" class="site-menu-link" active-class="site-menu-link--active"
          >Home</RouterLink
        >
        <RouterLink to="/learn" class="site-menu-link" active-class="site-menu-link--active"
          >Learn</RouterLink
        >
        <RouterLink to="/shop" class="site-menu-link" active-class="site-menu-link--active"
          >Shop</RouterLink
        >
        <RouterLink to="/search" class="site-menu-link" active-class="site-menu-link--active"
          >Reference</RouterLink
        >
        <template v-if="auth.isAuthenticated">
          <RouterLink to="/dashboard" class="site-menu-link" active-class="site-menu-link--active"
            >Dashboard</RouterLink
          >
          <RouterLink
            v-if="auth.role === 'admin' || auth.role === 'editor'"
            to="/admin"
            class="site-menu-link"
            >Admin</RouterLink
          >
        </template>
      </nav>
      <button
        v-if="auth.isAuthenticated"
        type="button"
        class="site-menu-action mt-4 w-full border-b-border text-b-ink"
        @click="handleLogout"
      >
        Sign out
      </button>
      <div v-else class="mt-4 grid grid-cols-2 gap-3">
        <RouterLink to="/login" class="site-menu-action border-b-border text-b-ink"
          >Sign in</RouterLink
        >
        <RouterLink
          to="/register"
          class="site-menu-action border-transparent text-white"
          :style="{ background: 'var(--brand-primary)' }"
          >Sign up</RouterLink
        >
      </div>
    </div>

    <!-- Inline search bar -->
    <div v-if="showSearch" class="bg-b-card border-t border-b-surface2 px-4 sm:px-5 md:px-7 py-2.5">
      <div class="max-w-content mx-auto flex items-center gap-2.5">
        <svg
          width="14"
          height="14"
          class="text-b-subtle shrink-0"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <circle cx="11" cy="11" r="8" />
          <line x1="21" y1="21" x2="16.65" y2="16.65" />
        </svg>
        <input
          ref="searchInput"
          v-model="searchQuery"
          type="search"
          enterkeyhint="search"
          aria-label="Search tutorials, tracks and tags"
          placeholder="search tutorials, tracks, tags…"
          class="site-nav-search flex-1 min-w-0 min-h-11 md:min-h-0 bg-transparent border-none font-mono text-[16px] md:text-[13px] text-b-ink placeholder-b-faint"
          @keyup.enter="submitSearch"
          @keyup.escape="showSearch = false"
        />
        <button
          type="button"
          class="px-2 py-1.5 rounded border border-b-border bg-b-surface font-mono text-[11px] text-b-muted"
          @click="showSearch = false"
        >
          close
        </button>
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
  transition:
    color 0.15s,
    background 0.15s;
}
.site-nav-link:hover {
  color: var(--color-ink, #111827);
  background: var(--color-surface2, #f3f4f6);
}
.site-nav-link--active {
  font-weight: 600;
  color: var(--brand-primary);
  background: transparent;
}
.site-nav-search:focus {
  outline: none;
}
.site-nav-search::-webkit-search-cancel-button {
  display: none;
}

/* Shown below 960 px only */
.site-nav-icon {
  display: inline-flex;
  width: 44px;
  height: 44px;
  align-items: center;
  justify-content: center;
  border-radius: var(--brand-radius);
  color: var(--b-ink);
}
@media (min-width: 960px) {
  .site-nav-icon {
    display: none;
  }
}

.site-menu-link {
  display: flex;
  align-items: center;
  min-height: 48px;
  font-size: 16px;
  color: var(--b-ink-2);
  text-decoration: none;
  border-bottom: 1px solid var(--b-border);
}
.site-menu-link--active {
  font-weight: 600;
  color: var(--brand-primary);
}
.site-menu-action {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 46px;
  border-width: 1px;
  border-style: solid;
  border-radius: var(--brand-radius);
  font-size: 15px;
  font-weight: 600;
  text-decoration: none;
}
</style>
