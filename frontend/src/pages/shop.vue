<route lang="json">
{ "meta": { "requiresAuth": false } }
</route>

<script setup lang="ts">
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { useShopStore } from '@/stores/shop'
import SiteNav from '@/components/SiteNav.vue'
import SiteFooter from '@/components/SiteFooter.vue'
import { readable } from '@/utils/contrast'
import { setPageMeta } from '@/utils/pageMeta'
import { CATEGORY_META, categoryLabel, type Product, type CategoryKey } from '@/types/shop'

const route = useRoute()
const shopStore = useShopStore()

const CATEGORIES = CATEGORY_META

// ── State ─────────────────────────────────────────────────────────────────────

const selectedCategory = ref<'all' | CategoryKey>('all')
const inStockOnly = ref(false)
const usedInTutorial = ref(false)
const hasBundleSavings = ref(false)
const sortBy = ref<'featured' | 'price_asc' | 'price_desc' | 'name'>('featured')
const searchQuery = ref('')

onMounted(async () => {
  setPageMeta(
    'Shop · techlearn',
    'Microcontrollers, sensors, boards and tools to follow along with the TechLearn tutorials.',
  )
  // Left behind by the demo cart that was here until v0.3.0
  try {
    localStorage.removeItem('techlearn_shop_cart')
  } catch {
    /* ignore */
  }

  if (!shopStore.loaded) await loadParts()
})

// Storefront fetches everything at once for client-side filtering; use max per_page
function loadParts() {
  return shopStore.fetchAll({ page: 1, per_page: 100 })
}

// A link to one part (/shop?sku=TL-MCU-001) scrolls to it and marks it
const linkedSku = ref<string | null>(null)

watch([() => route.query.sku, () => shopStore.loaded], async ([sku, loaded]) => {
  linkedSku.value = null
  if (!loaded || typeof sku !== 'string' || !products.value.some(p => p.sku === sku)) return
  resetFilters()
  linkedSku.value = sku
  await nextTick()
  document.getElementById(`part-${sku}`)?.scrollIntoView({ block: 'center' })
})

function resetFilters() {
  selectedCategory.value = 'all'
  inStockOnly.value = false
  usedInTutorial.value = false
  hasBundleSavings.value = false
  searchQuery.value = ''
}

// ── Computed ──────────────────────────────────────────────────────────────────

const loading = computed(() => !shopStore.loaded && !shopStore.error)
const products = computed<Product[]>(() => shopStore.products)

const categoryCounts = computed<Record<string, number>>(() => {
  // Prefer the server-provided counts (cheap aggregate); fall back to client counting
  const fromApi = shopStore.categories
  if (fromApi && fromApi.all > 0) {
    return fromApi as Record<string, number>
  }
  const counts: Record<string, number> = { all: products.value.length }
  for (const p of products.value) counts[p.category] = (counts[p.category] ?? 0) + 1
  return counts
})

// Counted from the catalogue; '—' until it has loaded
const summary = computed(() => {
  const list = products.value
  const count = (n: number) => (shopStore.loaded ? n : '—')
  return [
    { label: 'Parts', value: count(list.length) },
    { label: 'In stock', value: count(list.filter(p => p.stock === 'in_stock').length) },
    { label: 'Low stock', value: count(list.filter(p => p.stock === 'low').length) },
    { label: 'Categories', value: count(new Set(list.map(p => p.category)).size) },
  ]
})

const filteredProducts = computed<Product[]>(() => {
  let list = products.value
  if (selectedCategory.value !== 'all')
    list = list.filter(p => p.category === selectedCategory.value)
  if (inStockOnly.value) list = list.filter(p => p.stock !== 'backorder')
  if (usedInTutorial.value) list = list.filter(p => (p.tutorial_paths?.length ?? 0) > 0)
  if (hasBundleSavings.value) list = list.filter(p => p.badge === 'bundle_savings')

  const q = searchQuery.value.trim().toLowerCase()
  if (q) {
    list = list.filter(
      p =>
        p.name.toLowerCase().includes(q) ||
        p.sku.toLowerCase().includes(q) ||
        p.description.toLowerCase().includes(q) ||
        p.tags.some(t => t.toLowerCase().includes(q)),
    )
  }

  switch (sortBy.value) {
    case 'price_asc':
      return [...list].sort((a, b) => a.price - b.price)
    case 'price_desc':
      return [...list].sort((a, b) => b.price - a.price)
    case 'name':
      return [...list].sort((a, b) => a.name.localeCompare(b.name))
    default:
      return list
  }
})

// ── Helpers ────────────────────────────────────────────────────────────────────

function stockBadge(p: Product) {
  if (p.stock === 'in_stock') return { label: 'IN STOCK', color: '#1E9A4A' }
  if (p.stock === 'low')
    return { label: p.stock_count ? `LOW · ${p.stock_count}` : 'LOW STOCK', color: '#C98A14' }
  if (p.stock === 'backorder') return { label: 'BACKORDER', color: '#C14040' }
  return { label: '', color: '#9AA1AC' }
}

function specialBadge(p: Product): { label: string; style: 'dark' | 'blue' } | null {
  if (p.badge === 'staff_pick') return { label: 'STAFF PICK', style: 'dark' }
  if (p.badge === 'best_seller') return { label: 'BEST SELLER', style: 'dark' }
  if (p.badge === 'workshop_favourite') return { label: 'WORKSHOP FAVOURITE', style: 'dark' }
  if (p.badge === 'new') return { label: 'NEW', style: 'blue' }
  if (p.badge === 'bundle_savings')
    return {
      label: p.bundle_savings ? `BUNDLE SAVES $${p.bundle_savings}` : 'BUNDLE',
      style: 'blue',
    }
  return null
}

function fmtPrice(p: number): string {
  return `$${p.toFixed(2)}`
}

function heroSrc(p: Product): string | null {
  const id = p.image_ids?.[0]
  return id ? `/media/${id}?variant=thumbnail` : null
}
</script>

<template>
  <div class="tl-shop-page">
    <!-- ── Nav ────────────────────────────────────────────────────────────── -->
    <SiteNav />

    <!-- ── Hero ───────────────────────────────────────────────────────────── -->
    <section class="tl-shop-hero">
      <div class="tl-shop-hero-inner">
        <div class="tl-shop-hero-text">
          <h1 class="tl-shop-title">Parts for following the tutorials.</h1>
          <p class="tl-shop-sub">
            Microcontrollers, sensors, carrier PCBs, cables and tools, with links to the tutorials
            that use them. This is a catalogue for now: you can’t order here yet.
          </p>
        </div>
        <aside class="tl-shop-warehouse">
          <p class="tl-shop-warehouse-title">CATALOGUE</p>
          <dl class="tl-shop-warehouse-list">
            <div v-for="row in summary" :key="row.label">
              <dt>{{ row.label }}</dt>
              <dd>{{ row.value }}</dd>
            </div>
          </dl>
        </aside>
      </div>
    </section>

    <!-- ── Main: sidebar + product grid ──────────────────────────────────── -->
    <section class="tl-shop-main">
      <div class="tl-shop-main-inner">
        <!-- Sidebar -->
        <aside class="tl-shop-sidebar">
          <div>
            <p class="tl-shop-side-title">CATEGORIES</p>
            <ul class="tl-shop-cat-list">
              <li v-for="cat in CATEGORIES" :key="cat.key">
                <button
                  class="tl-shop-cat-item"
                  :class="{ 'tl-shop-cat-item--active': selectedCategory === cat.key }"
                  @click="selectedCategory = cat.key as any"
                >
                  <span class="tl-shop-cat-icon">{{ cat.icon }}</span>
                  <span class="tl-shop-cat-label">{{ cat.label }}</span>
                  <span class="tl-shop-cat-count">{{ categoryCounts[cat.key] ?? 0 }}</span>
                </button>
              </li>
            </ul>
          </div>

          <div>
            <p class="tl-shop-side-title">FILTERS</p>
            <div class="tl-shop-filters">
              <label class="tl-shop-filter">
                <input type="checkbox" v-model="inStockOnly" />
                <span>In stock only</span>
              </label>
              <label class="tl-shop-filter">
                <input type="checkbox" v-model="usedInTutorial" />
                <span>Used in a tutorial</span>
              </label>
              <label class="tl-shop-filter">
                <input type="checkbox" v-model="hasBundleSavings" />
                <span>Has bundle savings</span>
              </label>
            </div>
          </div>
        </aside>

        <!-- Product grid -->
        <div class="tl-shop-grid-wrap">
          <div class="tl-shop-grid-head">
            <p class="tl-shop-grid-status">
              {{
                selectedCategory === 'all'
                  ? 'ALL CATEGORIES'
                  : categoryLabel(selectedCategory).toUpperCase()
              }}
              <span class="tl-shop-grid-sep">·</span>
              SHOWING {{ filteredProducts.length }} / {{ products.length }}
            </p>
            <label class="tl-shop-sort">
              <span>sort ·</span>
              <select v-model="sortBy">
                <option value="featured">featured ▾</option>
                <option value="price_asc">price ↑</option>
                <option value="price_desc">price ↓</option>
                <option value="name">name</option>
              </select>
            </label>
          </div>

          <!-- Loading skeleton -->
          <div v-if="loading" class="tl-shop-grid">
            <div v-for="n in 6" :key="n" class="tl-shop-product tl-shop-product--skeleton">
              <div class="tl-shop-cover" />
              <div class="tl-shop-body">
                <div class="tl-shop-skel tl-shop-skel--short" />
                <div class="tl-shop-skel tl-shop-skel--title" />
                <div class="tl-shop-skel" />
                <div class="tl-shop-skel tl-shop-skel--short" />
              </div>
            </div>
          </div>

          <div v-else-if="!shopStore.loaded" class="tl-shop-empty" role="alert">
            <p>The parts couldn’t be loaded. Check your connection, then try again.</p>
            <button class="tl-shop-empty-reset" @click="loadParts">Try again</button>
          </div>

          <div v-else-if="filteredProducts.length === 0" class="tl-shop-empty">
            <p>No products match your filters.</p>
            <button class="tl-shop-empty-reset" @click="resetFilters">Reset filters</button>
          </div>

          <div v-else class="tl-shop-grid">
            <article
              v-for="p in filteredProducts"
              :id="`part-${p.sku}`"
              :key="p.sku"
              class="tl-shop-product"
              :class="{ 'tl-shop-product--linked': linkedSku === p.sku }"
            >
              <!-- Cover -->
              <div class="tl-shop-cover" :class="{ 'tl-shop-cover--has-img': heroSrc(p) }">
                <img v-if="heroSrc(p)" :src="heroSrc(p)!" :alt="p.name" class="tl-shop-cover-img" />
                <span class="tl-shop-cover-sku">{{ p.sku }}</span>
                <span
                  v-if="specialBadge(p)"
                  class="tl-shop-cover-badge"
                  :class="`tl-shop-cover-badge--${specialBadge(p)!.style}`"
                  >{{ specialBadge(p)!.label }}</span
                >
                <span v-if="!heroSrc(p)" class="tl-shop-cover-center">{{ p.sku }}</span>
                <span class="tl-shop-cover-stock" :style="{ color: readable(stockBadge(p).color) }">
                  <span
                    class="tl-shop-stock-dot"
                    :style="{ background: stockBadge(p).color }"
                  ></span>
                  {{ stockBadge(p).label }}
                </span>
              </div>

              <!-- Body -->
              <div class="tl-shop-body">
                <p class="tl-shop-category">{{ categoryLabel(p.category).toUpperCase() }}</p>
                <h2 class="tl-shop-product-name">{{ p.name }}</h2>
                <p class="tl-shop-desc">{{ p.description }}</p>

                <div v-if="p.tags.length > 0" class="tl-shop-tags">
                  <span v-for="tag in p.tags" :key="tag" class="tl-shop-tag">{{ tag }}</span>
                </div>

                <RouterLink
                  v-if="p.tutorial_paths && p.tutorial_paths.length > 0"
                  class="tl-shop-tutorial-link"
                  :to="`/tutorial/${p.tutorial_paths[0]}`"
                >
                  <svg
                    width="11"
                    height="11"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2.5"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  >
                    <line x1="7" y1="17" x2="17" y2="7" />
                    <polyline points="7 7 17 7 17 17" />
                  </svg>
                  <span class="tl-shop-tutorial-path"
                    ><span class="tl-shop-tutorial-prefix">/tutorial/</span>
                    {{ p.tutorial_paths[0] }}</span
                  >
                  <span v-if="p.tutorial_paths.length > 1" class="tl-shop-tutorial-plus"
                    >+{{ p.tutorial_paths.length - 1 }}</span
                  >
                </RouterLink>
              </div>

              <!-- Footer -->
              <div class="tl-shop-foot">
                <span class="tl-shop-price">{{ fmtPrice(p.price) }}</span>
              </div>
            </article>
          </div>
        </div>
      </div>
    </section>

    <SiteFooter />
  </div>
</template>

<style scoped>
.tl-shop-page {
  min-height: 100vh;
  background: var(--b-surface);
  font-family: var(--font-sans);
  color: var(--b-ink);
}

/* ── Nav ────────────────────────────────────────────────────────────────────── */
.tl-shop-nav {
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
  position: sticky;
  top: 0;
  z-index: 30;
}
.tl-shop-nav-inner {
  max-width: 1400px;
  margin: 0 auto;
  padding: 0 32px;
  height: 64px;
  display: flex;
  align-items: center;
  gap: 40px;
}
.tl-shop-logo {
  display: flex;
  align-items: center;
  gap: 10px;
  text-decoration: none;
  flex-shrink: 0;
}
.tl-shop-logo-icon {
  width: 26px;
  height: 26px;
  border-radius: var(--brand-radius);
  background: var(--brand-primary);
  color: var(--brand-on);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.tl-shop-logo-name {
  font-size: 17px;
  font-weight: 700;
  color: #0e1116;
}

.tl-shop-nav-links {
  display: flex;
  align-items: center;
  gap: 0;
  height: 64px;
}
.tl-shop-nav-link {
  position: relative;
  font-size: 14px;
  color: #5b6573;
  text-decoration: none;
  padding: 0 14px;
  height: 100%;
  display: flex;
  align-items: center;
  transition: color 0.15s;
}
.tl-shop-nav-link:hover {
  color: #0e1116;
}
.tl-shop-nav-link--active {
  color: #0e1116;
  font-weight: 500;
}
.tl-shop-nav-link--active::after {
  content: '';
  position: absolute;
  left: 14px;
  right: 14px;
  bottom: -1px;
  height: 2px;
  background: var(--brand-primary);
}

.tl-shop-nav-right {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-left: auto;
}
.tl-shop-search {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 14px;
  border: 1px solid #e4e7ed;
  border-radius: var(--brand-radius);
  background: #fff;
  width: 260px;
  color: var(--b-subtle);
  transition: border-color 0.15s;
}
.tl-shop-search:focus-within {
  border-color: var(--brand-primary);
}
.tl-shop-search input {
  border: none;
  outline: none;
  flex: 1;
  font-size: 13px;
  color: #0e1116;
  background: transparent;
  font-family: inherit;
}
.tl-shop-search input::placeholder {
  color: var(--b-subtle);
}

/* ── Hero ───────────────────────────────────────────────────────────────────── */
.tl-shop-hero {
  padding: 56px 0 48px;
}
.tl-shop-hero-inner {
  max-width: 1400px;
  margin: 0 auto;
  padding: 0 32px;
  display: grid;
  grid-template-columns: 1fr 320px;
  gap: 48px;
  align-items: start;
}
.tl-shop-title {
  font-size: 52px;
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.05;
  color: #0e1116;
  margin: 0 0 20px;
  max-width: 820px;
}
.tl-shop-sub {
  font-size: 15px;
  color: #5b6573;
  line-height: 1.6;
  max-width: 560px;
  margin: 0;
}
.tl-shop-warehouse {
  background: #eef0f4;
  border-radius: var(--brand-radius);
  padding: 20px 24px;
}
.tl-shop-warehouse-title {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.12em;
  color: var(--b-muted);
  margin: 0 0 12px;
  text-transform: uppercase;
}
.tl-shop-warehouse-list {
  margin: 0;
  padding: 0;
}
.tl-shop-warehouse-list > div {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  padding: 7px 0;
  font-size: 12.5px;
}
.tl-shop-warehouse-list > div + div {
  border-top: 1px dashed #d9dce2;
}
.tl-shop-warehouse-list dt {
  color: #5b6573;
}
.tl-shop-warehouse-list dd {
  margin: 0;
  color: #0e1116;
  font-weight: 500;
  font-variant-numeric: tabular-nums;
}

/* ── Main grid layout ───────────────────────────────────────────────────────── */
.tl-shop-main {
  padding: 0 0 64px;
  border-top: 1px solid #e4e7ed;
}
.tl-shop-main-inner {
  max-width: 1400px;
  margin: 0 auto;
  padding: 32px;
  display: grid;
  grid-template-columns: 230px 1fr;
  gap: 40px;
  align-items: start;
}

/* Sidebar */
.tl-shop-sidebar {
  display: flex;
  flex-direction: column;
  gap: 28px;
  position: sticky;
  top: 88px;
}
.tl-shop-side-title {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.12em;
  color: var(--b-subtle);
  margin: 0 0 10px;
  text-transform: uppercase;
}
.tl-shop-cat-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.tl-shop-cat-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  width: 100%;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--brand-radius);
  cursor: pointer;
  font-family: inherit;
  font-size: 13px;
  color: #5b6573;
  text-align: left;
  transition:
    background 0.15s,
    color 0.15s,
    border-color 0.15s;
}
.tl-shop-cat-item:hover {
  background: #eef0f4;
  color: #0e1116;
}
.tl-shop-cat-item--active {
  background: #fff;
  color: #0e1116;
  font-weight: 500;
  border-color: #e4e7ed;
}
.tl-shop-cat-icon {
  width: 14px;
  text-align: center;
  color: var(--b-muted);
  font-size: 12px;
}
.tl-shop-cat-item--active .tl-shop-cat-icon {
  color: var(--brand-primary);
}
.tl-shop-cat-label {
  flex: 1;
}
.tl-shop-cat-count {
  font-size: 11px;
  color: var(--b-muted);
  font-variant-numeric: tabular-nums;
}

/* Filters */
.tl-shop-filters {
  display: flex;
  flex-direction: column;
  gap: 9px;
}
.tl-shop-filter {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #2b323d;
  cursor: pointer;
  user-select: none;
}
.tl-shop-filter input[type='checkbox'] {
  width: 14px;
  height: 14px;
  accent-color: var(--brand-primary);
  cursor: pointer;
}

/* ── Grid head ──────────────────────────────────────────────────────────────── */
.tl-shop-grid-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 18px;
}
.tl-shop-grid-status {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.1em;
  color: #5b6573;
  margin: 0;
  text-transform: uppercase;
}
.tl-shop-grid-sep {
  margin: 0 6px;
  color: var(--b-subtle);
}
.tl-shop-sort {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #5b6573;
}
.tl-shop-sort select {
  background: transparent;
  border: none;
  outline: none;
  color: #0e1116;
  font-family: inherit;
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
}

/* ── Product grid ───────────────────────────────────────────────────────────── */
.tl-shop-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
}
.tl-shop-product {
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: var(--brand-radius);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  transition:
    border-color 0.15s,
    box-shadow 0.15s,
    transform 0.15s;
}
.tl-shop-product:hover {
  border-color: #9aa1ac;
  box-shadow: 0 2px 12px rgba(14, 17, 22, 0.06);
}
.tl-shop-product--skeleton {
  pointer-events: none;
  opacity: 0.7;
}
.tl-shop-product--skeleton .tl-shop-cover {
  background: #eceef2;
  animation: skel-pulse 1.4s ease-in-out infinite;
}
.tl-shop-skel {
  height: 12px;
  border-radius: var(--chip-radius);
  background: #eceef2;
  animation: skel-pulse 1.4s ease-in-out infinite;
}
.tl-shop-skel--short {
  width: 40%;
}
.tl-shop-skel--title {
  height: 18px;
  width: 75%;
}
@keyframes skel-pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

/* The part a link pointed at */
.tl-shop-product--linked {
  border-color: var(--brand-primary);
  box-shadow: 0 0 0 1px var(--brand-primary);
}

/* Cover */
.tl-shop-cover {
  position: relative;
  aspect-ratio: 1 / 0.72;
  border-bottom: 1px solid #e4e7ed;
  display: flex;
  align-items: center;
  justify-content: center;
  background: repeating-linear-gradient(45deg, #eceef2 0 1px, transparent 1px 14px), #f5f6f8;
}
.tl-shop-cover-sku {
  position: absolute;
  top: 10px;
  left: 10px;
  padding: 3px 9px;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: var(--chip-radius);
  font-family: var(--font-mono);
  font-size: 10px;
  color: #2b323d;
  letter-spacing: 0.04em;
  font-weight: 500;
}
.tl-shop-cover-badge {
  position: absolute;
  top: 10px;
  right: 10px;
  padding: 4px 10px;
  border-radius: var(--chip-radius);
  font-size: 9.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.tl-shop-cover-badge--dark {
  background: #0e1116;
  color: #fff;
}
.tl-shop-cover-badge--blue {
  background: var(--brand-primary);
  color: var(--brand-on);
}
.tl-shop-cover--has-img {
  background: #111;
}
.tl-shop-cover-img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  opacity: 0.92;
}
.tl-shop-cover--has-img .tl-shop-cover-sku {
  z-index: 1;
  background: rgba(14, 17, 22, 0.65);
  border-color: rgba(255, 255, 255, 0.1);
  color: #fff;
}
.tl-shop-cover--has-img .tl-shop-cover-stock {
  z-index: 1;
  background: rgba(14, 17, 22, 0.65);
  color: #fff !important;
}
.tl-shop-cover--has-img .tl-shop-cover-badge {
  z-index: 1;
}
.tl-shop-cover-center {
  font-family: var(--font-mono);
  font-size: 17px;
  color: var(--b-muted);
  letter-spacing: 0.04em;
  font-weight: 400;
}
.tl-shop-cover-stock {
  position: absolute;
  bottom: 10px;
  right: 10px;
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 9.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
  background: rgba(255, 255, 255, 0.9);
  padding: 3px 8px;
  border-radius: var(--chip-radius);
}
.tl-shop-stock-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  flex-shrink: 0;
}

/* Body */
.tl-shop-body {
  padding: 16px 18px 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex: 1;
}
.tl-shop-category {
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.12em;
  color: var(--b-subtle);
  margin: 0;
  text-transform: uppercase;
}
.tl-shop-product-name {
  font-size: 15px;
  font-weight: 600;
  color: #0e1116;
  margin: 0;
  line-height: 1.3;
}
.tl-shop-desc {
  font-size: 12.5px;
  color: #5b6573;
  line-height: 1.55;
  margin: 0;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.tl-shop-tags {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
  margin-top: 4px;
}
.tl-shop-tag {
  font-size: 10.5px;
  padding: 2px 8px;
  background: #eef0f4;
  color: #5b6573;
  border-radius: var(--brand-radius);
  font-family: var(--font-mono);
}
.tl-shop-tutorial-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--brand-primary);
  text-decoration: none;
  margin-top: 4px;
}
.tl-shop-tutorial-link:hover {
  text-decoration: underline;
}
.tl-shop-tutorial-prefix {
  color: var(--b-subtle);
}
.tl-shop-tutorial-plus {
  font-size: 11px;
  color: var(--b-subtle);
  margin-left: 2px;
}

/* Footer */
.tl-shop-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 18px 18px;
  border-top: 1px solid #eef0f4;
  margin-top: 6px;
}
.tl-shop-price {
  font-size: 18px;
  font-weight: 700;
  color: #0e1116;
  font-variant-numeric: tabular-nums;
}

/* Empty state */
.tl-shop-empty {
  padding: 80px 0;
  text-align: center;
  color: var(--b-subtle);
  font-size: 13px;
}
.tl-shop-empty-reset {
  margin-top: 12px;
  padding: 7px 16px;
  background: transparent;
  border: 1px solid #e4e7ed;
  border-radius: var(--brand-radius);
  color: var(--brand-primary);
  font-size: 12px;
  font-family: inherit;
  cursor: pointer;
  transition: border-color 0.15s;
}
.tl-shop-empty-reset:hover {
  border-color: var(--brand-primary);
}

/* Responsive */
@media (max-width: 1100px) {
  .tl-shop-hero-inner {
    grid-template-columns: 1fr;
  }
  .tl-shop-warehouse {
    max-width: 320px;
  }
  .tl-shop-main-inner {
    grid-template-columns: 1fr;
  }
  .tl-shop-sidebar {
    position: static;
  }
  .tl-shop-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
@media (max-width: 640px) {
  .tl-shop-nav-inner {
    padding: 0 16px;
    gap: 16px;
  }
  .tl-shop-nav-links {
    display: none;
  }
  .tl-shop-search {
    width: 140px;
  }
  .tl-shop-hero-inner {
    padding: 0 16px;
  }
  .tl-shop-main-inner {
    padding: 24px 16px;
  }
  .tl-shop-title {
    font-size: 32px;
  }
  .tl-shop-grid {
    grid-template-columns: 1fr;
  }
}
</style>
