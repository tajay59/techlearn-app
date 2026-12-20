<route lang="json">
{ "meta": { "requiresAuth": false } }
</route>

<script setup lang="ts">
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { useShopStore } from '@/stores/shop'
import SiteNav from '@/components/SiteNav.vue'
import { setPageMeta } from '@/utils/pageMeta'
import { CATEGORY_META, categoryLabel, type Product, type CategoryKey } from '@/types/shop'

const route     = useRoute()
const shopStore = useShopStore()

const CATEGORIES = CATEGORY_META

// ── State ─────────────────────────────────────────────────────────────────────

const selectedCategory = ref<'all' | CategoryKey>('all')
const inStockOnly      = ref(false)
const usedInTutorial   = ref(false)
const hasBundleSavings = ref(false)
const sortBy           = ref<'featured' | 'price_asc' | 'price_desc' | 'name'>('featured')
const searchQuery      = ref('')

const cart           = ref<Record<string, number>>({})
const checkoutToast  = ref(false)
const justAdded      = ref<string | null>(null)

// Load cart and fetch catalog
onMounted(async () => {
  setPageMeta('Shop · techlearn', 'Microcontrollers, sensors, boards and tools to follow along with the TechLearn tutorials.')
  try {
    const stored = localStorage.getItem('techlearn_shop_cart')
    if (stored) {
      cart.value = JSON.parse(stored)
    } else {
      cart.value = { 'TL-PCB-202': 1, 'TL-SEN-101': 1 }
    }
  } catch { /* ignore */ }

  if (!shopStore.loaded) {
    // Storefront fetches everything at once for client-side filtering; use max page_size
    await shopStore.fetchAll({ page: 1, page_size: 100 })
  }
})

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
  inStockOnly.value      = false
  usedInTutorial.value   = false
  hasBundleSavings.value = false
  searchQuery.value      = ''
}

watch(cart, (val) => {
  try { localStorage.setItem('techlearn_shop_cart', JSON.stringify(val)) } catch { /* ignore */ }
}, { deep: true })

// ── Computed ──────────────────────────────────────────────────────────────────

const loading  = computed(() => shopStore.loading && !shopStore.loaded)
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

const skuTotal     = computed(() => shopStore.warehouse?.skus      ?? products.value.length)
const inStockCount = computed(() => shopStore.warehouse?.in_stock  ?? products.value.filter(p => p.stock === 'in_stock').length)
const sameDayCutoff = computed(() => shopStore.warehouse?.same_day_cutoff ?? '16:00 CET')
const labEngineers  = computed(() => shopStore.warehouse?.lab_engineers   ?? 4)

const filteredProducts = computed<Product[]>(() => {
  let list = products.value
  if (selectedCategory.value !== 'all') list = list.filter(p => p.category === selectedCategory.value)
  if (inStockOnly.value)                list = list.filter(p => p.stock !== 'backorder')
  if (usedInTutorial.value)             list = list.filter(p => (p.tutorial_paths?.length ?? 0) > 0)
  if (hasBundleSavings.value)           list = list.filter(p => p.badge === 'bundle_savings')

  const q = searchQuery.value.trim().toLowerCase()
  if (q) {
    list = list.filter(p =>
      p.name.toLowerCase().includes(q) ||
      p.sku.toLowerCase().includes(q) ||
      p.description.toLowerCase().includes(q) ||
      p.tags.some(t => t.toLowerCase().includes(q))
    )
  }

  switch (sortBy.value) {
    case 'price_asc':  return [...list].sort((a, b) => a.price - b.price)
    case 'price_desc': return [...list].sort((a, b) => b.price - a.price)
    case 'name':       return [...list].sort((a, b) => a.name.localeCompare(b.name))
    default:           return list
  }
})

const cartItems = computed(() =>
  Object.entries(cart.value)
    .map(([sku, qty]) => {
      const p = products.value.find(pr => pr.sku === sku)
      return p ? { ...p, qty } : null
    })
    .filter((x): x is Product & { qty: number } => x !== null)
)

const cartSubtotal = computed(() => cartItems.value.reduce((s, item) => s + item.price * item.qty, 0))

// ── Helpers ────────────────────────────────────────────────────────────────────

function stockBadge(p: Product) {
  if (p.stock === 'in_stock')   return { label: 'IN STOCK',                       color: '#1E9A4A' }
  if (p.stock === 'low')        return { label: `LOW · ${p.stock_count ?? 0}`,    color: '#C98A14' }
  if (p.stock === 'backorder')  return { label: 'BACKORDER',                      color: '#C14040' }
  return { label: '', color: '#9AA1AC' }
}

function specialBadge(p: Product): { label: string; style: 'dark' | 'blue' } | null {
  if (p.badge === 'staff_pick')         return { label: 'STAFF PICK',                              style: 'dark' }
  if (p.badge === 'best_seller')        return { label: 'BEST SELLER',                             style: 'dark' }
  if (p.badge === 'workshop_favourite') return { label: 'WORKSHOP FAVOURITE',                      style: 'dark' }
  if (p.badge === 'new')                return { label: 'NEW',                                     style: 'blue' }
  if (p.badge === 'bundle_savings')     return { label: `BUNDLE SAVES $${p.bundle_savings ?? 0}`,  style: 'blue' }
  return null
}

function fmtPrice(p: number): string {
  return `$${p.toFixed(2)}`
}

function truncate(s: string, n: number): string {
  return s.length > n ? s.slice(0, n - 1) + '…' : s
}

// ── Actions ────────────────────────────────────────────────────────────────────

function addToCart(sku: string) {
  cart.value = { ...cart.value, [sku]: (cart.value[sku] ?? 0) + 1 }
  justAdded.value = sku
  setTimeout(() => { if (justAdded.value === sku) justAdded.value = null }, 1200)
}

function removeFromCart(sku: string) {
  const next = { ...cart.value }
  delete next[sku]
  cart.value = next
}

function clearCart() { cart.value = {} }

function checkout() {
  if (cartItems.value.length === 0) return
  // Stub for the internal hardware library — would POST to an inventory svc in production
  checkoutToast.value = true
  clearCart()
  setTimeout(() => { checkoutToast.value = false }, 4500)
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
          <p class="tl-shop-eyebrow">
            <span class="tl-shop-eyebrow-dot"></span>
            SHOP · INTERNAL HARDWARE
          </p>
          <h1 class="tl-shop-title">Every part our tutorials reach for — on the shelf, at cost.</h1>
          <p class="tl-shop-sub">Microcontrollers, sensors, carrier PCBs, cables and tools. Hot-linked from the tutorials that use them.</p>
        </div>
        <aside class="tl-shop-warehouse">
          <p class="tl-shop-warehouse-title">WAREHOUSE</p>
          <dl class="tl-shop-warehouse-list">
            <div><dt>SKUs</dt><dd>{{ skuTotal }}</dd></div>
            <div><dt>In stock</dt><dd>{{ inStockCount }} / {{ skuTotal }}</dd></div>
            <div><dt>Categories</dt><dd>{{ shopStore.warehouse?.categories ?? 5 }}</dd></div>
            <div><dt>Same-day cutoff</dt><dd>{{ sameDayCutoff }}</dd></div>
            <div><dt>Lab</dt><dd><span class="tl-shop-warehouse-link">{{ shopStore.warehouse?.lab_status ?? 'open' }} · {{ labEngineers }} engineers</span></dd></div>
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

          <!-- Cart panel -->
          <div class="tl-shop-cart-panel">
            <p class="tl-shop-cart-panel-title">CART</p>
            <p v-if="cartItems.length === 0" class="tl-shop-cart-empty">
              Empty. Click <strong>+ Add</strong> to drop parts in.
            </p>
            <ul v-else class="tl-shop-cart-items">
              <li v-for="item in cartItems" :key="item.sku" class="tl-shop-cart-item">
                <div class="tl-shop-cart-thumb">
                  <img v-if="heroSrc(item)" :src="heroSrc(item)!" :alt="item.name" />
                  <span v-else class="tl-shop-cart-thumb-placeholder">{{ item.sku.slice(0, 2) }}</span>
                </div>
                <span class="tl-shop-cart-item-name" :title="item.name">{{ truncate(item.name, 16) }}</span>
                <span class="tl-shop-cart-item-price">{{ fmtPrice(item.price * item.qty) }}</span>
                <button class="tl-shop-cart-item-remove" @click="removeFromCart(item.sku)" :aria-label="`Remove ${item.name}`">×</button>
              </li>
            </ul>
            <div v-if="cartItems.length > 0" class="tl-shop-cart-subtotal">
              <span>SUBTOTAL</span>
              <strong>{{ fmtPrice(cartSubtotal) }}</strong>
            </div>
            <button
              class="tl-shop-checkout-btn"
              :disabled="cartItems.length === 0"
              @click="checkout"
            >Checkout →</button>
          </div>
        </aside>

        <!-- Product grid -->
        <div class="tl-shop-grid-wrap">
          <div class="tl-shop-grid-head">
            <p class="tl-shop-grid-status">
              {{ selectedCategory === 'all' ? 'ALL CATEGORIES' : categoryLabel(selectedCategory).toUpperCase() }}
              <span class="tl-shop-grid-sep">·</span>
              SHOWING {{ filteredProducts.length }} / {{ skuTotal }}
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
              :class="{ 'tl-shop-product--added': justAdded === p.sku, 'tl-shop-product--linked': linkedSku === p.sku }"
            >
              <!-- Cover -->
              <div class="tl-shop-cover" :class="{ 'tl-shop-cover--has-img': heroSrc(p) }">
                <img v-if="heroSrc(p)" :src="heroSrc(p)!" :alt="p.name" class="tl-shop-cover-img" />
                <span class="tl-shop-cover-sku">{{ p.sku }}</span>
                <span
                  v-if="specialBadge(p)"
                  class="tl-shop-cover-badge"
                  :class="`tl-shop-cover-badge--${specialBadge(p)!.style}`"
                >{{ specialBadge(p)!.label }}</span>
                <span v-if="!heroSrc(p)" class="tl-shop-cover-center">{{ p.sku }}</span>
                <span class="tl-shop-cover-stock" :style="{ color: stockBadge(p).color }">
                  <span class="tl-shop-stock-dot" :style="{ background: stockBadge(p).color }"></span>
                  {{ stockBadge(p).label }}
                </span>
              </div>

              <!-- Body -->
              <div class="tl-shop-body">
                <p class="tl-shop-category">{{ categoryLabel(p.category).toUpperCase() }}</p>
                <h3 class="tl-shop-product-name">{{ p.name }}</h3>
                <p class="tl-shop-desc">{{ p.description }}</p>

                <div v-if="p.tags.length > 0" class="tl-shop-tags">
                  <span v-for="tag in p.tags" :key="tag" class="tl-shop-tag">{{ tag }}</span>
                </div>

                <RouterLink
                  v-if="p.tutorial_paths && p.tutorial_paths.length > 0"
                  class="tl-shop-tutorial-link"
                  :to="`/tutorial/${p.tutorial_paths[0]}`"
                >
                  <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                    <line x1="7" y1="17" x2="17" y2="7"/><polyline points="7 7 17 7 17 17"/>
                  </svg>
                  <span class="tl-shop-tutorial-path"><span class="tl-shop-tutorial-prefix">/tutorial/</span> {{ p.tutorial_paths[0] }}</span>
                  <span v-if="p.tutorial_paths.length > 1" class="tl-shop-tutorial-plus">+{{ p.tutorial_paths.length - 1 }}</span>
                </RouterLink>
              </div>

              <!-- Footer -->
              <div class="tl-shop-foot">
                <span class="tl-shop-price">{{ fmtPrice(p.price) }}</span>
                <button
                  v-if="p.stock !== 'backorder'"
                  class="tl-shop-add-btn"
                  @click="addToCart(p.sku)"
                >+ Add</button>
                <button
                  v-else
                  class="tl-shop-add-btn tl-shop-add-btn--notify"
                  @click="addToCart(p.sku)"
                >Notify</button>
              </div>
            </article>
          </div>
        </div>
      </div>
    </section>

    <!-- ── Bottom features strip ──────────────────────────────────────────── -->
    <section class="tl-shop-features">
      <div class="tl-shop-features-inner">
        <div class="tl-shop-feature">
          <p class="tl-shop-feature-title">SHIPPING</p>
          <p class="tl-shop-feature-text">Same-day before 16:00 CET. Tracked via internal courier.</p>
        </div>
        <div class="tl-shop-feature">
          <p class="tl-shop-feature-title">PRICING</p>
          <p class="tl-shop-feature-text">Internal · net cost passthrough · no markup.</p>
        </div>
        <div class="tl-shop-feature">
          <p class="tl-shop-feature-title">CROSS-LINKED</p>
          <p class="tl-shop-feature-text">Every part lists the tutorials it appears in.</p>
        </div>
        <div class="tl-shop-feature">
          <p class="tl-shop-feature-title">LAB SUPPORT</p>
          <p class="tl-shop-feature-text">Ask in #hardware or open a ticket via /admin/help.</p>
        </div>
      </div>
    </section>

    <!-- ── Toast on checkout ──────────────────────────────────────────────── -->
    <Transition name="fade">
      <div v-if="checkoutToast" class="tl-shop-toast">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="20 6 9 17 4 12"/>
        </svg>
        Order submitted. Pickup at lab — 16:00 CET cutoff.
      </div>
    </Transition>

  </div>
</template>

<style scoped>
.tl-shop-page {
  min-height: 100vh;
  background: #F8F9FB;
  font-family: 'Geist', system-ui, sans-serif;
  color: #0E1116;
}

/* ── Nav ────────────────────────────────────────────────────────────────────── */
.tl-shop-nav {
  background: #fff;
  border-bottom: 1px solid #E4E7ED;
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
  border-radius: 7px;
  background: var(--brand-primary);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.tl-shop-logo-name { font-size: 17px; font-weight: 700; color: #0E1116; }

.tl-shop-nav-links {
  display: flex;
  align-items: center;
  gap: 0;
  height: 64px;
}
.tl-shop-nav-link {
  position: relative;
  font-size: 14px;
  color: #5B6573;
  text-decoration: none;
  padding: 0 14px;
  height: 100%;
  display: flex;
  align-items: center;
  transition: color 0.15s;
}
.tl-shop-nav-link:hover { color: #0E1116; }
.tl-shop-nav-link--active { color: #0E1116; font-weight: 500; }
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
  border: 1px solid #E4E7ED;
  border-radius: 10px;
  background: #fff;
  width: 260px;
  color: #9AA1AC;
  transition: border-color 0.15s;
}
.tl-shop-search:focus-within { border-color: var(--brand-primary); }
.tl-shop-search input {
  border: none;
  outline: none;
  flex: 1;
  font-size: 13px;
  color: #0E1116;
  background: transparent;
  font-family: inherit;
}
.tl-shop-search input::placeholder { color: #9AA1AC; }

.tl-shop-cart-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  border: 1px solid #E4E7ED;
  border-radius: 10px;
  background: #fff;
  cursor: pointer;
  font-size: 13px;
  color: #0E1116;
  font-family: inherit;
  position: relative;
  transition: border-color 0.15s;
}
.tl-shop-cart-btn:hover { border-color: #9AA1AC; }
.tl-shop-cart-count {
  position: absolute;
  top: -7px;
  right: -7px;
  background: var(--brand-primary);
  color: #fff;
  padding: 1px 7px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
  min-width: 20px;
  text-align: center;
  font-variant-numeric: tabular-nums;
  box-shadow: 0 0 0 2px #fff;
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
.tl-shop-eyebrow {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.12em;
  color: #5B6573;
  text-transform: uppercase;
  margin: 0 0 24px;
}
.tl-shop-eyebrow-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--brand-primary);
}
.tl-shop-title {
  font-size: 52px;
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.05;
  color: #0E1116;
  margin: 0 0 20px;
  max-width: 820px;
}
.tl-shop-sub {
  font-size: 15px;
  color: #5B6573;
  line-height: 1.6;
  max-width: 560px;
  margin: 0;
}
.tl-shop-warehouse {
  background: #EEF0F4;
  border-radius: 10px;
  padding: 20px 24px;
}
.tl-shop-warehouse-title {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.12em;
  color: #9AA1AC;
  margin: 0 0 12px;
  text-transform: uppercase;
}
.tl-shop-warehouse-list { margin: 0; padding: 0; }
.tl-shop-warehouse-list > div {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  padding: 7px 0;
  font-size: 12.5px;
}
.tl-shop-warehouse-list > div + div { border-top: 1px dashed #D9DCE2; }
.tl-shop-warehouse-list dt { color: #5B6573; }
.tl-shop-warehouse-list dd {
  margin: 0;
  color: #0E1116;
  font-weight: 500;
  font-variant-numeric: tabular-nums;
}
.tl-shop-warehouse-link {
  color: var(--brand-primary);
  text-decoration: none;
  cursor: pointer;
  font-weight: 500;
}
.tl-shop-warehouse-link:hover { text-decoration: underline; }

/* ── Main grid layout ───────────────────────────────────────────────────────── */
.tl-shop-main {
  padding: 0 0 64px;
  border-top: 1px solid #E4E7ED;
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
  color: #9AA1AC;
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
  border-radius: 8px;
  cursor: pointer;
  font-family: inherit;
  font-size: 13px;
  color: #5B6573;
  text-align: left;
  transition: background 0.15s, color 0.15s, border-color 0.15s;
}
.tl-shop-cat-item:hover { background: #EEF0F4; color: #0E1116; }
.tl-shop-cat-item--active {
  background: #fff;
  color: #0E1116;
  font-weight: 500;
  border-color: #E4E7ED;
}
.tl-shop-cat-icon {
  width: 14px;
  text-align: center;
  color: #9AA1AC;
  font-size: 12px;
}
.tl-shop-cat-item--active .tl-shop-cat-icon { color: var(--brand-primary); }
.tl-shop-cat-label { flex: 1; }
.tl-shop-cat-count {
  font-size: 11px;
  color: #9AA1AC;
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
  color: #2B323D;
  cursor: pointer;
  user-select: none;
}
.tl-shop-filter input[type="checkbox"] {
  width: 14px;
  height: 14px;
  accent-color: var(--brand-primary);
  cursor: pointer;
}

/* Cart panel */
.tl-shop-cart-panel {
  background: #fff;
  border: 1px solid #E4E7ED;
  border-radius: 10px;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.tl-shop-cart-panel-title {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.12em;
  color: #9AA1AC;
  margin: 0;
  text-transform: uppercase;
}
.tl-shop-cart-empty {
  font-size: 12px;
  color: #9AA1AC;
  text-align: center;
  padding: 4px 0;
  margin: 0;
  line-height: 1.5;
}
.tl-shop-cart-empty strong { color: var(--brand-primary); font-weight: 600; }
.tl-shop-cart-items {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 7px;
}
.tl-shop-cart-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}
.tl-shop-cart-thumb {
  width: 30px;
  height: 30px;
  border-radius: 5px;
  overflow: hidden;
  flex-shrink: 0;
  background: #EEF0F4;
  display: flex;
  align-items: center;
  justify-content: center;
}
.tl-shop-cart-thumb img { width: 100%; height: 100%; object-fit: cover; }
.tl-shop-cart-thumb-placeholder { font-size: 9px; font-weight: 700; color: #9AA1AC; }
.tl-shop-cart-item-name { flex: 1; color: #2B323D; }
.tl-shop-cart-item-price {
  color: #0E1116;
  font-weight: 500;
  font-variant-numeric: tabular-nums;
}
.tl-shop-cart-item-remove {
  background: none;
  border: none;
  color: #9AA1AC;
  cursor: pointer;
  padding: 0 2px;
  font-size: 16px;
  line-height: 1;
  font-family: inherit;
}
.tl-shop-cart-item-remove:hover { color: #DC2626; }
.tl-shop-cart-subtotal {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  padding-top: 10px;
  border-top: 1px solid #E4E7ED;
}
.tl-shop-cart-subtotal span {
  color: #9AA1AC;
  letter-spacing: 0.1em;
  font-weight: 600;
  font-size: 10px;
}
.tl-shop-cart-subtotal strong {
  font-size: 17px;
  color: #0E1116;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.tl-shop-checkout-btn {
  padding: 10px;
  background: var(--brand-primary);
  color: #fff;
  border: none;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  font-family: inherit;
  transition: background 0.15s, opacity 0.15s;
}
.tl-shop-checkout-btn:hover:not(:disabled) { background: color-mix(in srgb, var(--brand-primary) 85%, white); }
.tl-shop-checkout-btn:disabled { opacity: 0.4; cursor: not-allowed; }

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
  color: #5B6573;
  margin: 0;
  text-transform: uppercase;
}
.tl-shop-grid-sep { margin: 0 6px; color: #9AA1AC; }
.tl-shop-sort {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #5B6573;
}
.tl-shop-sort select {
  background: transparent;
  border: none;
  outline: none;
  color: #0E1116;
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
  border: 1px solid #E4E7ED;
  border-radius: 10px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  transition: border-color 0.15s, box-shadow 0.15s, transform 0.15s;
}
.tl-shop-product:hover {
  border-color: #9AA1AC;
  box-shadow: 0 2px 12px rgba(14,17,22,0.06);
}
.tl-shop-product--added {
  animation: cart-pop 0.6s ease-out;
}
.tl-shop-product--skeleton {
  pointer-events: none;
  opacity: 0.7;
}
.tl-shop-product--skeleton .tl-shop-cover {
  background: #ECEEF2;
  animation: skel-pulse 1.4s ease-in-out infinite;
}
.tl-shop-skel {
  height: 12px;
  border-radius: 4px;
  background: #ECEEF2;
  animation: skel-pulse 1.4s ease-in-out infinite;
}
.tl-shop-skel--short { width: 40%; }
.tl-shop-skel--title { height: 18px; width: 75%; }
@keyframes skel-pulse {
  0%, 100% { opacity: 1; }
  50%      { opacity: 0.5; }
}

/* The part a link pointed at */
.tl-shop-product--linked { border-color: var(--brand-primary); box-shadow: 0 0 0 1px var(--brand-primary); }

/* Cover */
.tl-shop-cover {
  position: relative;
  aspect-ratio: 1 / 0.72;
  border-bottom: 1px solid #E4E7ED;
  display: flex;
  align-items: center;
  justify-content: center;
  background:
    repeating-linear-gradient(
      45deg,
      #ECEEF2 0 1px,
      transparent 1px 14px
    ),
    #F5F6F8;
}
.tl-shop-cover-sku {
  position: absolute;
  top: 10px;
  left: 10px;
  padding: 3px 9px;
  background: #fff;
  border: 1px solid #E4E7ED;
  border-radius: 4px;
  font-family: 'Geist Mono', 'JetBrains Mono', monospace;
  font-size: 10px;
  color: #2B323D;
  letter-spacing: 0.04em;
  font-weight: 500;
}
.tl-shop-cover-badge {
  position: absolute;
  top: 10px;
  right: 10px;
  padding: 4px 10px;
  border-radius: 4px;
  font-size: 9.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.tl-shop-cover-badge--dark { background: #0E1116; color: #fff; }
.tl-shop-cover-badge--blue { background: var(--brand-primary); color: #fff; }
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
  background: rgba(14,17,22,0.65);
  border-color: rgba(255,255,255,0.1);
  color: #fff;
}
.tl-shop-cover--has-img .tl-shop-cover-stock {
  z-index: 1;
  background: rgba(14,17,22,0.65);
  color: #fff !important;
}
.tl-shop-cover--has-img .tl-shop-cover-badge {
  z-index: 1;
}
.tl-shop-cover-center {
  font-family: 'Geist Mono', monospace;
  font-size: 17px;
  color: #C5C8CE;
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
  background: rgba(255,255,255,0.9);
  padding: 3px 8px;
  border-radius: 4px;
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
  color: #9AA1AC;
  margin: 0;
  text-transform: uppercase;
}
.tl-shop-product-name {
  font-size: 15px;
  font-weight: 600;
  color: #0E1116;
  margin: 0;
  line-height: 1.3;
}
.tl-shop-desc {
  font-size: 12.5px;
  color: #5B6573;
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
  background: #EEF0F4;
  color: #5B6573;
  border-radius: 5px;
  font-family: 'Geist Mono', 'JetBrains Mono', monospace;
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
.tl-shop-tutorial-link:hover { text-decoration: underline; }
.tl-shop-tutorial-prefix { color: #9AA1AC; }
.tl-shop-tutorial-plus { font-size: 11px; color: #9AA1AC; margin-left: 2px; }

/* Footer */
.tl-shop-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 18px 18px;
  border-top: 1px solid #EEF0F4;
  margin-top: 6px;
}
.tl-shop-price {
  font-size: 18px;
  font-weight: 700;
  color: #0E1116;
  font-variant-numeric: tabular-nums;
}
.tl-shop-add-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 8px 20px;
  background: var(--brand-primary);
  color: #fff;
  border: none;
  border-radius: 7px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  font-family: inherit;
  transition: background 0.15s;
}
.tl-shop-add-btn:hover { background: color-mix(in srgb, var(--brand-primary) 85%, white); }
.tl-shop-add-btn--notify {
  background: transparent;
  color: var(--brand-primary);
  border: 1.5px solid var(--brand-primary);
  padding: 6.5px 18px;
}
.tl-shop-add-btn--notify:hover { background: var(--brand-primary); color: #fff; }

/* Empty state */
.tl-shop-empty {
  padding: 80px 0;
  text-align: center;
  color: #9AA1AC;
  font-size: 13px;
}
.tl-shop-empty-reset {
  margin-top: 12px;
  padding: 7px 16px;
  background: transparent;
  border: 1px solid #E4E7ED;
  border-radius: 7px;
  color: var(--brand-primary);
  font-size: 12px;
  font-family: inherit;
  cursor: pointer;
  transition: border-color 0.15s;
}
.tl-shop-empty-reset:hover { border-color: var(--brand-primary); }

/* ── Bottom features strip ─────────────────────────────────────────────────── */
.tl-shop-features {
  border-top: 1px solid #E4E7ED;
  padding: 40px 0 64px;
  background: #fff;
}
.tl-shop-features-inner {
  max-width: 1400px;
  margin: 0 auto;
  padding: 0 32px;
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 40px;
}
.tl-shop-feature {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.tl-shop-feature-title {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.12em;
  color: var(--brand-primary);
  margin: 0;
  text-transform: uppercase;
}
.tl-shop-feature-text {
  font-size: 12.5px;
  color: #5B6573;
  line-height: 1.55;
  margin: 0;
}
@media (max-width: 1100px) {
  .tl-shop-features-inner { grid-template-columns: repeat(2, 1fr); gap: 28px; }
}
@media (max-width: 640px) {
  .tl-shop-features-inner { grid-template-columns: 1fr; }
}

/* Toast */
.tl-shop-toast {
  position: fixed;
  bottom: 32px;
  left: 50%;
  transform: translateX(-50%);
  background: #0E1116;
  color: #fff;
  padding: 14px 22px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 13px;
  font-weight: 500;
  box-shadow: 0 8px 32px rgba(0,0,0,0.2);
  z-index: 100;
}
.tl-shop-toast svg { color: #1E9A4A; }

/* Animations */
@keyframes cart-pop {
  0%   { transform: scale(1); }
  30%  { transform: scale(1.02); box-shadow: 0 6px 24px rgba(19,50,80,0.25); }
  100% { transform: scale(1); }
}
.fade-enter-active, .fade-leave-active { transition: opacity 0.25s, transform 0.25s; }
.fade-enter-from, .fade-leave-to { opacity: 0; transform: translate(-50%, 8px); }

/* Responsive */
@media (max-width: 1100px) {
  .tl-shop-hero-inner { grid-template-columns: 1fr; }
  .tl-shop-warehouse { max-width: 320px; }
  .tl-shop-main-inner { grid-template-columns: 1fr; }
  .tl-shop-sidebar { position: static; }
  .tl-shop-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 640px) {
  .tl-shop-nav-inner { padding: 0 16px; gap: 16px; }
  .tl-shop-nav-links { display: none; }
  .tl-shop-search { width: 140px; }
  .tl-shop-hero-inner { padding: 0 16px; }
  .tl-shop-main-inner { padding: 24px 16px; }
  .tl-shop-title { font-size: 32px; }
  .tl-shop-grid { grid-template-columns: 1fr; }
}
</style>
