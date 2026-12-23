<script setup lang="ts">
import { computed } from 'vue'
import { useAuthStore } from '@/stores/auth'

// Only pages that exist, and only those the reader can open.
const auth = useAuthStore()
const year = new Date().getFullYear()

const groups = computed(() => {
  const list = [
    {
      title: 'Explore',
      links: [
        { to: '/learn', label: 'Learn' },
        { to: '/search', label: 'Search' },
        { to: '/shop', label: 'Shop' },
      ],
    },
  ]
  if (auth.isAuthenticated) {
    const links = [{ to: '/dashboard', label: 'Dashboard' }]
    if (auth.hasRole('author', 'editor', 'admin'))
      links.push({ to: '/builder/new', label: 'New tutorial' })
    list.push({ title: 'Your work', links })
  } else {
    list.push({
      title: 'Account',
      links: [
        { to: '/login', label: 'Sign in' },
        { to: '/register', label: 'Sign up' },
      ],
    })
  }
  if (auth.hasRole('admin')) {
    list.push({
      title: 'Admin',
      links: [
        { to: '/admin', label: 'Overview' },
        { to: '/admin/mqtt', label: 'MQTT brokers' },
        { to: '/admin/assets', label: 'Assets' },
        { to: '/admin/theme', label: 'Theme' },
      ],
    })
  }
  return list
})
</script>

<template>
  <footer class="bg-b-card border-t border-b-border">
    <div
      class="max-w-content mx-auto px-4 sm:px-5 md:px-7 py-9 flex flex-col md:flex-row md:justify-between gap-8"
    >
      <div>
        <div class="flex items-center gap-2 mb-3">
          <svg width="20" height="20" viewBox="0 0 22 22" aria-hidden="true">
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
          <span class="display font-semibold text-[15px] text-b-ink">techlearn</span>
        </div>
        <p class="text-[13px] text-b-muted leading-relaxed max-w-[280px]">
          Free, hands-on tutorials for electronics, IoT and software engineering.
        </p>
      </div>

      <nav class="grid grid-cols-2 sm:flex gap-x-16 gap-y-8" aria-label="Footer">
        <div v-for="g in groups" :key="g.title">
          <p class="text-[13px] font-semibold text-b-ink mb-1">{{ g.title }}</p>
          <ul class="list-none p-0 m-0">
            <li v-for="l in g.links" :key="l.to">
              <RouterLink
                :to="l.to"
                class="inline-block py-1.5 text-[13px] text-b-muted hover:text-b-ink hover:underline no-underline transition-colors"
                >{{ l.label }}</RouterLink
              >
            </li>
          </ul>
        </div>
      </nav>
    </div>
    <div class="border-t border-b-border bg-b-surface">
      <div
        class="max-w-content mx-auto px-4 sm:px-5 md:px-7 py-2 flex flex-wrap items-center justify-between gap-x-6 text-b-muted"
      >
        <p class="font-mono text-[11px]">© {{ year }} TechLearn</p>
        <div class="flex gap-x-5">
          <RouterLink
            to="/privacy"
            class="inline-block py-1.5 text-[13px] hover:text-b-ink hover:underline no-underline transition-colors"
            >Privacy</RouterLink
          >
          <RouterLink
            to="/terms"
            class="inline-block py-1.5 text-[13px] hover:text-b-ink hover:underline no-underline transition-colors"
            >Terms of Use</RouterLink
          >
          <!-- Not a page of the app: nginx serves it (docs/api/REFERENCE.md, section 6). -->
          <a
            href="/developers/api/"
            class="inline-block py-1.5 text-[13px] hover:text-b-ink hover:underline no-underline transition-colors"
            >API</a
          >
        </div>
      </div>
    </div>
  </footer>
</template>
