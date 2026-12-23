<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { ref, computed, onMounted, reactive, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useShopStore } from '@/stores/shop'
import {
  productSchema,
  emptyProductForm,
  formatIssues,
  CATEGORY_VALUES,
  STOCK_VALUES,
  BADGE_VALUES,
  type ProductFormValues,
} from '@/schemas/product'
import { CATEGORY_META, type Product } from '@/types/shop'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import api from '@/composables/useApi'
import type { Asset } from '@/composables/useAssets'
import AdminLayout from '@/components/admin/AdminLayout.vue'

// PrimeVue components — used for ALL form inputs
import InputText from 'primevue/inputtext'
import InputNumber from 'primevue/inputnumber'
import Textarea from 'primevue/textarea'
import Select from 'primevue/select'
import InputChips from 'primevue/inputchips'
import Dialog from 'primevue/dialog'
import Button from 'primevue/button'
import IconField from 'primevue/iconfield'
import InputIcon from 'primevue/inputicon'
import Tag from 'primevue/tag'
import ConfirmDialog from 'primevue/confirmdialog'
import Toast from 'primevue/toast'
import { useConfirm } from 'primevue/useconfirm'
import { useToast } from 'primevue/usetoast'
import { apiErrorMessage } from '@/utils/apiError'

const route = useRoute()
const router = useRouter()
const shop = useShopStore()
const toast = useToast()
const confirm = useConfirm()

// ── Sidebar definition (matches every other admin page) ────────────────────────

const SVG: Record<string, string> = {
  dashboard: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>`,
  bar_chart: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/><line x1="2" y1="20" x2="22" y2="20"/></svg>`,
  article: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>`,
  perm_media: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="2"/><path d="m2 15 6-6 4 4 4-4 6 6"/><circle cx="8.5" cy="8.5" r="1.5"/></svg>`,
  inventory_2: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 8.35V20a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V8.35A2 2 0 0 1 3.26 6.5l8-3.2a2 2 0 0 1 1.48 0l8 3.2A2 2 0 0 1 22 8.35z"/><path d="M6 18h12"/><path d="M6 14h12"/><rect x="8" y="10" width="8" height="4"/></svg>`,
  group: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>`,
  manage_history: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/></svg>`,
  sensors: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5.636 5.636a9 9 0 1 0 12.728 0"/><path d="M8.464 8.464a5 5 0 1 0 7.072 0"/><circle cx="12" cy="12" r="1"/></svg>`,
  palette: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="13.5" cy="6.5" r=".5"/><circle cx="17.5" cy="10.5" r=".5"/><circle cx="8.5" cy="7.5" r=".5"/><circle cx="6.5" cy="12.5" r=".5"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2z"/></svg>`,
  settings: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>`,
}

// ── Filter / search / pagination state ────────────────────────────────────────

// Initialise from URL query params so links and refreshes preserve state
const search = ref((route.query.q as string) || '')
const categoryFilter = ref((route.query.category as string) || 'all')
const stockFilter = ref((route.query.stock as string) || 'all')
const sortBy = ref((route.query.sort as string) || 'featured')
const currentPage = ref(Number(route.query.page) || 1)

const STATUS_OPTIONS = [
  { key: 'all', label: 'All' },
  { key: 'in_stock', label: 'In stock' },
  { key: 'low', label: 'Low' },
  { key: 'backorder', label: 'Backorder' },
]

// ── URL sync ───────────────────────────────────────────────────────────────────

function syncUrl() {
  const q: Record<string, string> = {}
  if (currentPage.value > 1) q.page = String(currentPage.value)
  if (search.value.trim()) q.q = search.value.trim()
  if (categoryFilter.value !== 'all') q.category = categoryFilter.value
  if (stockFilter.value !== 'all') q.stock = stockFilter.value
  if (sortBy.value !== 'featured') q.sort = sortBy.value
  router.replace({ query: q })
}

// ── Fetch helpers ──────────────────────────────────────────────────────────────

function buildFetchParams() {
  return {
    page: currentPage.value,
    category: categoryFilter.value !== 'all' ? categoryFilter.value : null,
    stock: stockFilter.value !== 'all' ? stockFilter.value : null,
    sort: sortBy.value,
    q: search.value.trim() || null,
  }
}

async function loadPage() {
  syncUrl()
  await shop.fetchPage(buildFetchParams())
}

// Debounce for search input — fires 300 ms after the user stops typing
let _searchDebounce: ReturnType<typeof setTimeout> | null = null
function onSearchInput() {
  if (_searchDebounce) clearTimeout(_searchDebounce)
  _searchDebounce = setTimeout(() => {
    currentPage.value = 1
    loadPage()
  }, 300)
}

// Reset to page 1 and reload whenever a filter (not search) changes
watch([categoryFilter, stockFilter, sortBy], () => {
  currentPage.value = 1
  loadPage()
})

// ── Dialog state ──────────────────────────────────────────────────────────────

const showDialog = ref(false)
const editingId = ref<string | null>(null)
const submitting = ref(false)

const form = reactive<ProductFormValues>(emptyProductForm())
const errors = ref<Record<string, string>>({})

// ── Image gallery state ────────────────────────────────────────────────────────

const showImagePicker = ref(false)
const imageAssets = ref<Asset[]>([]) // resolved Asset objects for current form.image_ids
const imagesDragging = ref<number | null>(null) // index being dragged

async function resolveImageAssets(ids: string[]) {
  if (!ids.length) {
    imageAssets.value = []
    return
  }
  try {
    const results = await Promise.all(
      ids.map(id =>
        api
          .get<Asset>(`/assets/${id}`)
          .then(r => r.data)
          .catch(() => null),
      ),
    )
    imageAssets.value = results.filter((a): a is Asset => a !== null)
  } catch {
    imageAssets.value = []
  }
}

function onImagesSelected(selected: Asset[]) {
  const existing = new Set(form.image_ids)
  for (const a of selected) {
    if (!existing.has(a.id)) {
      form.image_ids.push(a.id)
      imageAssets.value.push(a)
    }
  }
}

function removeImage(idx: number) {
  form.image_ids.splice(idx, 1)
  imageAssets.value.splice(idx, 1)
}

function onImageDragStart(idx: number, e: DragEvent) {
  imagesDragging.value = idx
  e.dataTransfer!.effectAllowed = 'move'
}

function onImageDragOver(idx: number, e: DragEvent) {
  e.preventDefault()
  e.dataTransfer!.dropEffect = 'move'
  const from = imagesDragging.value
  if (from === null || from === idx) return
  // Swap
  const ids = [...form.image_ids]
  const assets = [...imageAssets.value]
  ids.splice(idx, 0, ids.splice(from, 1)[0])
  assets.splice(idx, 0, assets.splice(from, 1)[0])
  form.image_ids.splice(0, form.image_ids.length, ...ids)
  imageAssets.value = assets
  imagesDragging.value = idx
}

function onImageDragEnd() {
  imagesDragging.value = null
}

function thumbnailSrc(asset: Asset): string {
  return asset.thumbnail_path ? `/media/${asset.id}?variant=thumbnail` : `/media/${asset.id}`
}

const CATEGORY_OPTIONS = CATEGORY_VALUES.map(v => ({
  value: v,
  label: CATEGORY_META.find(c => c.key === v)?.label ?? v,
}))
const STOCK_OPTIONS = STOCK_VALUES.map(v => ({ value: v, label: humanize(v) }))
const BADGE_OPTIONS = [
  { value: null, label: '— None —' },
  ...BADGE_VALUES.map(v => ({ value: v, label: humanize(v) })),
]

function humanize(s: string): string {
  return s.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
}

// ── Lifecycle ──────────────────────────────────────────────────────────────────

onMounted(async () => {
  await Promise.all([shop.fetchPage(buildFetchParams()), shop.refreshCounts()])
})

// ── Derived ────────────────────────────────────────────────────────────────────

// Products come pre-filtered and pre-sorted from the server
const filtered = computed<Product[]>(() => shop.products)

const totals = computed(() => ({
  total: shop.warehouse?.skus ?? shop.total,
  in_stock: shop.warehouse?.in_stock ?? 0,
  low: shop.warehouse?.low ?? 0,
  backorder: shop.warehouse?.backorder ?? 0,
}))

// Pagination range label: "Showing 21–40 of 87"
const pageRangeLabel = computed(() => {
  const start = (shop.page - 1) * shop.pageSize + 1
  const end = Math.min(shop.page * shop.pageSize, shop.total)
  return shop.total === 0 ? '' : `Showing ${start}–${end} of ${shop.total}`
})

async function goToPage(p: number) {
  if (p < 1 || p > shop.pages || p === shop.page) return
  currentPage.value = p
  await loadPage()
}

// ── Form helpers ───────────────────────────────────────────────────────────────

function openCreate() {
  editingId.value = null
  Object.assign(form, emptyProductForm())
  imageAssets.value = []
  errors.value = {}
  showDialog.value = true
}

function openEdit(p: Product) {
  editingId.value = p.id
  Object.assign(form, {
    sku: p.sku,
    category: p.category,
    name: p.name,
    description: p.description ?? '',
    tags: [...(p.tags ?? [])],
    price: Number(p.price),
    stock: p.stock,
    stock_count: p.stock_count ?? null,
    badge: p.badge ?? null,
    bundle_savings: p.bundle_savings ?? null,
    tutorial_paths: [...(p.tutorial_paths ?? [])],
    image_ids: [...(p.image_ids ?? [])],
  })
  errors.value = {}
  showDialog.value = true
  resolveImageAssets(p.image_ids ?? [])
}

function closeDialog() {
  if (submitting.value) return
  showDialog.value = false
}

// Validate live whenever the user changes the form (debounced via watch flush)
watch(
  form,
  () => {
    if (Object.keys(errors.value).length === 0) return
    // Re-validate to clear errors as the user fixes them
    const result = productSchema.safeParse(form)
    errors.value = result.success ? {} : formatIssues(result.error.issues)
  },
  { deep: true },
)

async function submit() {
  const result = productSchema.safeParse(form)
  if (!result.success) {
    errors.value = formatIssues(result.error.issues)
    toast.add({
      severity: 'warn',
      summary: 'Check the form',
      detail: 'Some fields need attention.',
      life: 3500,
    })
    return
  }

  submitting.value = true
  errors.value = {}
  try {
    if (editingId.value) {
      const updated = await shop.update(editingId.value, result.data)
      toast.add({
        severity: 'success',
        summary: 'Product updated',
        detail: updated.name,
        life: 3000,
      })
    } else {
      const created = await shop.create(result.data)
      toast.add({
        severity: 'success',
        summary: 'Product created',
        detail: created.sku,
        life: 3000,
      })
    }
    showDialog.value = false
  } catch (err: any) {
    const detail = apiErrorMessage(err) ?? 'Save failed'
    toast.add({ severity: 'error', summary: 'Save failed', detail, life: 5000 })
  } finally {
    submitting.value = false
  }
}

async function retryLoad() {
  await shop.fetchPage(buildFetchParams())
}

function confirmDelete(p: Product) {
  confirm.require({
    header: 'Delete product?',
    message: `This will permanently remove "${p.name}" (${p.sku}). This cannot be undone.`,
    icon: 'pi pi-exclamation-triangle',
    acceptLabel: 'Delete permanently',
    rejectLabel: 'Cancel',
    acceptClass: '!bg-red-600 !border-red-600 hover:!bg-red-700',
    accept: async () => {
      try {
        await shop.remove(p.id)
        toast.add({ severity: 'success', summary: 'Deleted', detail: p.sku, life: 3000 })
      } catch (err: any) {
        const detail = apiErrorMessage(err) ?? 'Delete failed'
        toast.add({ severity: 'error', summary: 'Delete failed', detail, life: 5000 })
      }
    },
  })
}

// ── Render helpers ─────────────────────────────────────────────────────────────

function fmtPrice(n: number): string {
  return `$${n.toFixed(2)}`
}

function stockSeverity(s: string): 'success' | 'warn' | 'danger' | 'info' {
  if (s === 'in_stock') return 'success'
  if (s === 'low') return 'warn'
  if (s === 'backorder') return 'danger'
  return 'info'
}

function badgeSeverity(b: string | null | undefined): 'secondary' | 'info' {
  return b === 'new' || b === 'bundle_savings' ? 'info' : 'secondary'
}
</script>

<template>
  <AdminLayout>
    <!-- ── Main ──────────────────────────────────────────────────────────────── -->
    <div class="flex-1 flex flex-col min-w-0">
      <!-- Header -->
      <header class="h-14 bg-white border-b border-gray-200 flex items-center px-8 gap-3">
        <div>
          <p class="text-[10px] font-semibold text-gray-400 tracking-wider">CONTENT / PRODUCTS</p>
          <h1 class="text-sm font-bold text-gray-900 leading-tight">Shop catalog</h1>
        </div>
        <div class="ml-auto flex items-center gap-2">
          <IconField iconPosition="left" class="w-56">
            <InputIcon class="pi pi-search text-gray-400 text-[13px]" />
            <InputText
              v-model="search"
              placeholder="Search SKU, name, tag…"
              class="!text-xs !py-1.5 !w-full"
              size="small"
              @input="onSearchInput"
            />
          </IconField>
          <Button
            label="New product"
            icon="pi pi-plus"
            size="small"
            class="!bg-blue-600 !border-blue-600 hover:!bg-blue-700"
            @click="openCreate"
          />
        </div>
      </header>

      <main class="flex-1 flex flex-col min-h-0 overflow-hidden">
        <!-- KPI row -->
        <div class="px-8 pt-6">
          <div class="grid grid-cols-4 gap-4">
            <div class="bg-white border border-gray-200 rounded-xl p-4">
              <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-wider mb-1">
                Total SKUs
              </p>
              <p class="text-2xl font-bold text-gray-900">{{ totals.total }}</p>
            </div>
            <div class="bg-white border border-gray-200 rounded-xl p-4">
              <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-wider mb-1">
                In stock
              </p>
              <p class="text-2xl font-bold text-emerald-600">{{ totals.in_stock }}</p>
            </div>
            <div class="bg-white border border-gray-200 rounded-xl p-4">
              <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-wider mb-1">
                Low
              </p>
              <p class="text-2xl font-bold text-amber-600">{{ totals.low }}</p>
            </div>
            <div class="bg-white border border-gray-200 rounded-xl p-4">
              <p class="text-[10px] font-semibold text-gray-400 uppercase tracking-wider mb-1">
                Backorder
              </p>
              <p class="text-2xl font-bold text-red-600">{{ totals.backorder }}</p>
            </div>
          </div>
        </div>

        <!-- Filter tabs -->
        <div
          class="px-8 pt-5 pb-0 flex items-center gap-1 border-b border-gray-200 bg-transparent mt-4"
        >
          <button
            v-for="opt in STATUS_OPTIONS"
            :key="opt.key"
            class="flex items-center gap-1.5 px-3 py-2 text-xs font-medium border-b-2 transition-colors -mb-px"
            :class="
              stockFilter === opt.key
                ? 'border-gray-900 text-gray-900'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            "
            @click="stockFilter = opt.key"
          >
            {{ opt.label }}
          </button>

          <div class="ml-auto flex items-center gap-2 pb-2">
            <Select
              v-model="categoryFilter"
              :options="[{ value: 'all', label: 'All categories' }, ...CATEGORY_OPTIONS]"
              optionLabel="label"
              optionValue="value"
              size="small"
              class="!text-xs !w-44"
            />
            <Select
              v-model="sortBy"
              :options="[
                { value: 'featured', label: 'Featured' },
                { value: 'name', label: 'Name A–Z' },
                { value: 'price_asc', label: 'Price ↑' },
                { value: 'price_desc', label: 'Price ↓' },
              ]"
              optionLabel="label"
              optionValue="value"
              size="small"
              class="!text-xs !w-36"
            />
          </div>
        </div>

        <!-- Table -->
        <div class="flex-1 overflow-y-auto px-8 py-5">
          <!-- Error state -->
          <div
            v-if="shop.error"
            class="flex flex-col items-center justify-center py-16 text-center"
          >
            <div class="w-10 h-10 rounded-full bg-red-50 flex items-center justify-center mb-3">
              <svg
                class="w-5 h-5 text-red-400"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <circle cx="12" cy="12" r="10" />
                <line x1="12" y1="8" x2="12" y2="12" />
                <line x1="12" y1="16" x2="12.01" y2="16" />
              </svg>
            </div>
            <p class="text-sm font-medium text-gray-700 mb-1">Failed to load products</p>
            <p class="text-xs text-gray-400 mb-4">{{ shop.error }}</p>
            <button
              class="text-xs font-medium text-blue-600 hover:text-blue-800 underline"
              @click="retryLoad"
            >
              Retry
            </button>
          </div>

          <!-- Initial loading skeleton (only on first load with no data yet) -->
          <div v-else-if="shop.loading && !shop.loaded" class="space-y-2">
            <div
              v-for="n in 6"
              :key="n"
              class="h-14 bg-white rounded-xl border border-gray-200 animate-pulse"
            />
          </div>

          <!-- Empty -->
          <div
            v-else-if="filtered.length === 0 && !shop.loading"
            class="flex flex-col items-center justify-center py-20 text-center"
          >
            <span
              class="w-12 h-12 flex items-center text-gray-200 mb-4"
              v-html="SVG.inventory_2"
            ></span>
            <p class="text-sm text-gray-400">No products match your filters.</p>
          </div>

          <!-- Product table — dimmed while a new page loads (stale-while-revalidate) -->
          <div
            v-else
            class="bg-white rounded-xl border border-gray-200 overflow-hidden transition-opacity duration-150"
            :class="shop.loading ? 'opacity-50 pointer-events-none' : 'opacity-100'"
          >
            <table class="w-full text-left">
              <thead>
                <tr class="border-b border-gray-100 bg-gray-50">
                  <th class="w-14 px-3 py-3"></th>
                  <th
                    class="px-5 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    SKU
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Product
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Category
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Stock
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  >
                    Badge
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider text-right"
                  >
                    Price
                  </th>
                  <th
                    class="px-4 py-3 text-[10px] font-semibold text-gray-400 uppercase tracking-wider"
                  ></th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="p in filtered"
                  :key="p.id"
                  class="border-b border-gray-50 hover:bg-gray-50 transition-colors group"
                >
                  <!-- Image thumbnail -->
                  <td class="px-3 py-2">
                    <div
                      class="w-12 h-12 rounded-lg overflow-hidden border border-gray-100 shrink-0 flex items-center justify-center bg-gray-50"
                    >
                      <img
                        v-if="p.image_ids?.length"
                        :src="`/media/${p.image_ids[0]}?variant=thumbnail`"
                        :alt="p.name"
                        class="w-full h-full object-cover"
                        loading="lazy"
                      />
                      <svg
                        v-else
                        class="w-5 h-5 text-gray-300"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="1.5"
                        stroke-linecap="round"
                        stroke-linejoin="round"
                      >
                        <rect x="3" y="3" width="18" height="18" rx="2" />
                        <path d="m3 15 6-6 4 4 4-4 4 4" />
                        <circle cx="8.5" cy="8.5" r="1.5" />
                      </svg>
                    </div>
                  </td>
                  <td class="px-5 py-3 font-mono text-[11px] text-gray-600 whitespace-nowrap">
                    {{ p.sku }}
                  </td>
                  <td class="px-4 py-3 max-w-xs">
                    <p class="text-xs font-semibold text-gray-900 truncate">{{ p.name }}</p>
                    <p
                      v-if="p.tags.length > 0"
                      class="text-[10px] text-gray-400 truncate mt-0.5 font-mono"
                    >
                      {{ p.tags.join(' · ') }}
                    </p>
                  </td>
                  <td class="px-4 py-3">
                    <span
                      class="text-[10px] font-medium px-2 py-0.5 rounded-full bg-blue-50 text-blue-700"
                    >
                      {{ CATEGORY_META.find(c => c.key === p.category)?.label ?? p.category }}
                    </span>
                  </td>
                  <td class="px-4 py-3">
                    <Tag
                      :severity="stockSeverity(p.stock)"
                      :value="p.stock === 'low' ? `LOW · ${p.stock_count ?? 0}` : humanize(p.stock)"
                      class="!text-[10px] !font-bold !tracking-wider"
                    />
                  </td>
                  <td class="px-4 py-3">
                    <Tag
                      v-if="p.badge"
                      :severity="badgeSeverity(p.badge)"
                      :value="humanize(p.badge)"
                      class="!text-[10px]"
                    />
                    <span v-else class="text-[11px] text-gray-300">—</span>
                  </td>
                  <td class="px-4 py-3 text-right font-mono text-xs text-gray-900 font-semibold">
                    {{ fmtPrice(p.price) }}
                  </td>
                  <td class="px-4 py-3">
                    <div
                      class="flex items-center justify-end gap-1 opacity-0 group-hover:opacity-100 transition-opacity"
                    >
                      <Button
                        icon="pi pi-pencil"
                        severity="secondary"
                        text
                        rounded
                        size="small"
                        aria-label="Edit"
                        @click="openEdit(p)"
                      />
                      <Button
                        icon="pi pi-trash"
                        severity="danger"
                        text
                        rounded
                        size="small"
                        aria-label="Delete"
                        @click="confirmDelete(p)"
                      />
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>

            <!-- Pagination bar -->
            <div
              v-if="shop.pages > 1 || shop.total > 0"
              class="flex items-center justify-between px-5 py-3 border-t border-gray-100 bg-gray-50"
            >
              <span class="text-[11px] text-gray-400">{{ pageRangeLabel }}</span>
              <div class="flex items-center gap-1">
                <button
                  class="flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-[11px] font-medium transition-colors"
                  :class="
                    shop.page <= 1
                      ? 'text-gray-300 cursor-not-allowed'
                      : 'text-gray-600 hover:bg-gray-200'
                  "
                  :disabled="shop.page <= 1"
                  @click="goToPage(shop.page - 1)"
                >
                  <svg
                    class="w-3 h-3"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2.5"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  >
                    <polyline points="15 18 9 12 15 6" />
                  </svg>
                  Prev
                </button>

                <!-- Page number pills -->
                <template v-for="p in shop.pages" :key="p">
                  <!-- Always show first, last, and pages within 1 of current; show ellipsis for gaps -->
                  <template v-if="p === 1 || p === shop.pages || Math.abs(p - shop.page) <= 1">
                    <button
                      class="min-w-[28px] h-7 rounded-lg text-[11px] font-medium transition-colors"
                      :class="
                        p === shop.page
                          ? 'bg-gray-900 text-white'
                          : 'text-gray-600 hover:bg-gray-200'
                      "
                      @click="goToPage(p)"
                    >
                      {{ p }}
                    </button>
                  </template>
                  <span
                    v-else-if="p === shop.page - 2 || p === shop.page + 2"
                    class="text-[11px] text-gray-300 px-0.5"
                    >…</span
                  >
                </template>

                <button
                  class="flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-[11px] font-medium transition-colors"
                  :class="
                    shop.page >= shop.pages
                      ? 'text-gray-300 cursor-not-allowed'
                      : 'text-gray-600 hover:bg-gray-200'
                  "
                  :disabled="shop.page >= shop.pages"
                  @click="goToPage(shop.page + 1)"
                >
                  Next
                  <svg
                    class="w-3 h-3"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2.5"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                  >
                    <polyline points="9 18 15 12 9 6" />
                  </svg>
                </button>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>

    <!-- ── Create / Edit dialog ──────────────────────────────────────────────── -->
    <Dialog
      v-model:visible="showDialog"
      :header="editingId ? 'Edit product' : 'New product'"
      modal
      :draggable="false"
      :closable="!submitting"
      :style="{ width: '640px' }"
      :pt="{ root: { class: '!rounded-2xl' } }"
    >
      <form class="flex flex-col gap-4" @submit.prevent="submit">
        <!-- SKU + category -->
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-[11px] font-semibold text-gray-700 mb-1.5">SKU</label>
            <InputText
              v-model="form.sku"
              class="!w-full !text-xs !font-mono"
              :invalid="!!errors.sku"
              placeholder="TL-MCU-001"
            />
            <p v-if="errors.sku" class="text-[11px] text-red-600 mt-1">{{ errors.sku }}</p>
          </div>
          <div>
            <label class="block text-[11px] font-semibold text-gray-700 mb-1.5">Category</label>
            <Select
              v-model="form.category"
              :options="CATEGORY_OPTIONS"
              optionLabel="label"
              optionValue="value"
              class="!w-full !text-xs"
              :invalid="!!errors.category"
            />
            <p v-if="errors.category" class="text-[11px] text-red-600 mt-1">
              {{ errors.category }}
            </p>
          </div>
        </div>

        <!-- Name -->
        <div>
          <label class="block text-[11px] font-semibold text-gray-700 mb-1.5">Name</label>
          <InputText
            v-model="form.name"
            class="!w-full !text-xs"
            :invalid="!!errors.name"
            placeholder="ESP32-S3 DevKit"
          />
          <p v-if="errors.name" class="text-[11px] text-red-600 mt-1">{{ errors.name }}</p>
        </div>

        <!-- Description -->
        <div>
          <label class="block text-[11px] font-semibold text-gray-700 mb-1.5">Description</label>
          <Textarea
            v-model="form.description"
            rows="3"
            class="!w-full !text-xs"
            :invalid="!!errors.description"
            placeholder="Short product blurb…"
          />
          <p v-if="errors.description" class="text-[11px] text-red-600 mt-1">
            {{ errors.description }}
          </p>
        </div>

        <!-- Images -->
        <div>
          <div class="flex items-center justify-between mb-1.5">
            <label class="block text-[11px] font-semibold text-gray-700">Images</label>
            <button
              type="button"
              class="flex items-center gap-1 text-[11px] font-medium text-blue-600 hover:text-blue-800 transition-colors"
              @click="showImagePicker = true"
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                class="w-3 h-3"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2.5"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <line x1="12" y1="5" x2="12" y2="19" />
                <line x1="5" y1="12" x2="19" y2="12" />
              </svg>
              Add from library
            </button>
          </div>
          <div v-if="imageAssets.length > 0" class="flex flex-wrap gap-2">
            <div
              v-for="(asset, idx) in imageAssets"
              :key="asset.id"
              class="relative group cursor-grab select-none"
              draggable="true"
              @dragstart="onImageDragStart(idx, $event)"
              @dragover.prevent="onImageDragOver(idx, $event)"
              @dragend="onImageDragEnd"
            >
              <img
                :src="thumbnailSrc(asset)"
                :alt="asset.alt_text || asset.original_name"
                class="w-16 h-16 object-cover rounded-lg border border-gray-200"
              />
              <span
                v-if="idx === 0"
                class="absolute top-0.5 left-0.5 text-[8px] font-bold px-1 py-0.5 rounded bg-blue-600 text-white leading-none pointer-events-none"
                >Hero</span
              >
              <button
                type="button"
                class="absolute -top-1.5 -right-1.5 w-4 h-4 bg-red-500 text-white rounded-full hidden group-hover:flex items-center justify-center text-[10px] font-bold leading-none"
                @click="removeImage(idx)"
              >
                ×
              </button>
            </div>
          </div>
          <p v-else class="text-[11px] text-gray-400 italic">
            No images — click "Add from library" to pick images.
          </p>
          <p v-if="errors.image_ids" class="text-[11px] text-red-600 mt-1">
            {{ errors.image_ids }}
          </p>
        </div>

        <!-- Tags -->
        <div>
          <label class="block text-[11px] font-semibold text-gray-700 mb-1.5">Tags</label>
          <InputChips
            v-model="form.tags"
            class="!w-full"
            :inputClass="'!text-xs !font-mono'"
            separator=","
            :invalid="!!errors.tags"
            placeholder="Add tag and press Enter"
          />
          <p v-if="errors.tags" class="text-[11px] text-red-600 mt-1">{{ errors.tags }}</p>
        </div>

        <!-- Price + stock -->
        <div class="grid grid-cols-3 gap-3">
          <div>
            <label class="block text-[11px] font-semibold text-gray-700 mb-1.5">Price (USD)</label>
            <InputNumber
              v-model="form.price"
              mode="currency"
              currency="USD"
              locale="en-US"
              :minFractionDigits="2"
              :maxFractionDigits="2"
              :min="0"
              class="!w-full"
              inputClass="!text-xs !w-full"
              :invalid="!!errors.price"
            />
            <p v-if="errors.price" class="text-[11px] text-red-600 mt-1">{{ errors.price }}</p>
          </div>
          <div>
            <label class="block text-[11px] font-semibold text-gray-700 mb-1.5">Stock status</label>
            <Select
              v-model="form.stock"
              :options="STOCK_OPTIONS"
              optionLabel="label"
              optionValue="value"
              class="!w-full !text-xs"
            />
          </div>
          <div>
            <label class="block text-[11px] font-semibold text-gray-700 mb-1.5">Stock count</label>
            <InputNumber
              v-model="form.stock_count"
              :min="0"
              :disabled="form.stock !== 'low'"
              placeholder="e.g. 7"
              class="!w-full"
              inputClass="!text-xs !w-full"
              :invalid="!!errors.stock_count"
            />
            <p v-if="errors.stock_count" class="text-[11px] text-red-600 mt-1">
              {{ errors.stock_count }}
            </p>
          </div>
        </div>

        <!-- Badge + bundle savings -->
        <div class="grid grid-cols-3 gap-3">
          <div class="col-span-2">
            <label class="block text-[11px] font-semibold text-gray-700 mb-1.5">Badge</label>
            <Select
              v-model="form.badge"
              :options="BADGE_OPTIONS"
              optionLabel="label"
              optionValue="value"
              showClear
              class="!w-full !text-xs"
            />
          </div>
          <div>
            <label class="block text-[11px] font-semibold text-gray-700 mb-1.5"
              >Bundle saves $</label
            >
            <InputNumber
              v-model="form.bundle_savings"
              :min="0"
              :disabled="form.badge !== 'bundle_savings'"
              placeholder="9"
              class="!w-full"
              inputClass="!text-xs !w-full"
              :invalid="!!errors.bundle_savings"
            />
            <p v-if="errors.bundle_savings" class="text-[11px] text-red-600 mt-1">
              {{ errors.bundle_savings }}
            </p>
          </div>
        </div>

        <!-- Tutorial slugs -->
        <div>
          <label class="block text-[11px] font-semibold text-gray-700 mb-1.5"
            >Linked tutorial slugs</label
          >
          <InputChips
            v-model="form.tutorial_paths"
            class="!w-full"
            :inputClass="'!text-xs !font-mono'"
            separator=","
            :invalid="!!errors.tutorial_paths"
            placeholder="realtime-mqtt-vue3, edge-buffering"
          />
          <p v-if="errors.tutorial_paths" class="text-[11px] text-red-600 mt-1">
            {{ errors.tutorial_paths }}
          </p>
        </div>

        <!-- Actions -->
        <div class="flex items-center justify-end gap-2 pt-3 border-t border-gray-100">
          <Button
            type="button"
            label="Cancel"
            severity="secondary"
            text
            :disabled="submitting"
            @click="closeDialog"
          />
          <Button
            type="submit"
            :label="editingId ? 'Save changes' : 'Create product'"
            :loading="submitting"
            class="!bg-blue-600 !border-blue-600 hover:!bg-blue-700"
          />
        </div>
      </form>
    </Dialog>

    <AssetPickerDialog
      v-model="showImagePicker"
      :types="['image']"
      :multiple="true"
      purpose="product"
      @select-multiple="onImagesSelected"
    />

    <ConfirmDialog />
    <Toast position="top-right" />
  </AdminLayout>
</template>

<style scoped>
/* Light layout tweaks. All form styling comes from PrimeVue + Tailwind utilities. */
:deep(.p-inputtext) {
  font-family: inherit;
}
:deep(.p-select-label) {
  font-size: 12px;
}
:deep(.p-inputchips-multiple-container),
:deep(.p-chips-multiple-container) {
  min-height: 36px;
  padding: 4px 6px;
}
:deep(.p-inputchips-token),
:deep(.p-chip-token) {
  font-size: 11px;
}
:deep(.p-tag) {
  padding: 2px 8px;
}
</style>
