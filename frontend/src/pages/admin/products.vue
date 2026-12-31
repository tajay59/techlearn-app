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
import DataTable from '@/components/admin/DataTable.vue'
import StatRow from '@/components/admin/StatRow.vue'
import StatusDot from '@/components/shared/StatusDot.vue'

import { useConfirm } from '@/composables/useConfirm'
import { useFocusReturn } from '@/composables/useFocusReturn'
import { useToast } from '@/composables/useToast'
import { apiErrorMessage } from '@/utils/apiError'

const route = useRoute()
const router = useRouter()
const shop = useShopStore()
const toast = useToast()
const confirm = useConfirm()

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
useFocusReturn(showDialog)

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

/** Escape in an open list closes the list only. */
function onDialogEscape(e: KeyboardEvent) {
  if (!(e.target as Element).closest('[aria-expanded="true"]')) closeDialog()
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

async function confirmDelete(p: Product) {
  const yes = await confirm({
    title: 'Delete product?',
    message: `This will permanently remove "${p.name}" (${p.sku}). This cannot be undone.`,
    accept: 'Delete permanently',
    danger: true,
  })
  if (!yes) return
  try {
    await shop.remove(p.id)
    toast.add({ severity: 'success', summary: 'Deleted', detail: p.sku, life: 3000 })
  } catch (err: any) {
    const detail = apiErrorMessage(err) ?? 'Delete failed'
    toast.add({ severity: 'error', summary: 'Delete failed', detail, life: 5000 })
  }
}

// ── Render helpers ─────────────────────────────────────────────────────────────

function fmtPrice(n: number): string {
  return `$${n.toFixed(2)}`
}

function stockState(p: Product) {
  if (p.stock === 'low') return { tone: 'warn' as const, text: `LOW · ${p.stock_count ?? 0}` }
  const tone = p.stock === 'in_stock' ? 'ok' : p.stock === 'backorder' ? 'bad' : 'info'
  return { tone, text: humanize(p.stock) } as const
}

const numbers = computed(() => [
  { label: 'Total SKUs', value: totals.value.total },
  { label: 'In stock', value: totals.value.in_stock },
  { label: 'Low', value: totals.value.low },
  { label: 'Backorder', value: totals.value.backorder },
])

const columns = [
  { key: 'image', label: 'Picture', quiet: true, class: '!pr-0', wide: true },
  { key: 'name', label: 'Product', class: 'w-full max-w-0' },
  { key: 'sku', label: 'SKU' },
  { key: 'category', label: 'Category', wide: true },
  { key: 'stock', label: 'Stock' },
  { key: 'badge', label: 'Badge', wide: true },
  { key: 'price', label: 'Price', class: 'sm:text-right' },
  { key: 'actions', label: 'Actions', quiet: true },
]

/** The first page, the last, and those beside this one; null is a gap. */
const pageNumbers = computed(() => {
  const near = Array.from({ length: shop.pages }, (_, i) => i + 1).filter(
    n => n === 1 || n === shop.pages || Math.abs(n - shop.page) <= 1,
  )
  return near.flatMap((n, i) => (i && n - near[i - 1] > 1 ? [null, n] : [n]))
})
</script>

<template>
  <AdminLayout title="Shop catalog">
    <template #actions>
      <VBtn color="primary" @click="openCreate">
        <template #prepend><AppIcon icon="add" size="17" /></template>
        New product
      </VBtn>
    </template>

    <StatRow :items="numbers" class="mb-6" />

    <div class="mb-3 flex flex-wrap items-center gap-3">
      <div class="-mx-1 flex max-w-full gap-1 overflow-x-auto p-1" role="group" aria-label="Stock">
        <button
          v-for="opt in STATUS_OPTIONS"
          :key="opt.key"
          type="button"
          class="pick"
          :aria-pressed="stockFilter === opt.key"
          @click="stockFilter = opt.key"
        >
          {{ opt.label }}
        </button>
      </div>
      <div class="grid w-full grid-cols-2 gap-3 sm:ml-auto sm:flex sm:w-auto">
        <select v-model="categoryFilter" aria-label="Category" class="field sm:!w-44">
          <option value="all">All categories</option>
          <option v-for="c in CATEGORY_OPTIONS" :key="c.value" :value="c.value">
            {{ c.label }}
          </option>
        </select>
        <select v-model="sortBy" aria-label="Sort by" class="field sm:!w-36">
          <option value="featured">Featured</option>
          <option value="name">Name A–Z</option>
          <option value="price_asc">Price ↑</option>
          <option value="price_desc">Price ↓</option>
        </select>
        <div class="relative col-span-2 sm:w-60">
          <AppIcon
            icon="search"
            size="17"
            class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-b-muted"
          />
          <input
            v-model="search"
            type="text"
            aria-label="Search products"
            placeholder="Search SKU, name, tag…"
            class="field !pl-9"
            @input="onSearchInput"
          />
        </div>
      </div>
    </div>

    <div v-if="shop.error" role="alert" class="panel px-6 py-14 text-center">
      <p class="text-[15px] font-medium">Failed to load products</p>
      <p class="mb-4 mt-1 text-[13.5px] text-b-muted">{{ shop.error }}</p>
      <button type="button" class="btn" @click="retryLoad">Retry</button>
    </div>
    <DataTable
      v-else
      label="Products"
      :columns="columns"
      :rows="filtered"
      row-key="id"
      :loading="shop.loading"
    >
      <template #empty>No products match your filters.</template>
      <template #cell-image="{ row }">
        <span
          class="grid size-10 place-items-center overflow-hidden rounded-chip border border-b-border bg-b-surface text-b-muted"
        >
          <img
            v-if="row.image_ids?.length"
            :src="`/media/${row.image_ids[0]}?variant=thumbnail`"
            alt=""
            class="size-full object-cover"
            loading="lazy"
          />
          <AppIcon v-else icon="image_outline" size="18" />
        </span>
      </template>
      <template #cell-name="{ row }">
        <p class="truncate font-medium max-sm:whitespace-normal">{{ row.name }}</p>
        <p v-if="row.tags.length" class="mt-0.5 truncate font-mono text-[12px] text-b-muted">
          {{ row.tags.join(' · ') }}
        </p>
      </template>
      <template #cell-sku="{ row }">
        <span class="whitespace-nowrap font-mono text-[12px] text-b-ink2">{{ row.sku }}</span>
      </template>
      <template #cell-category="{ row }">
        <span class="whitespace-nowrap text-b-ink2">{{
          CATEGORY_META.find(c => c.key === row.category)?.label ?? row.category
        }}</span>
      </template>
      <template #cell-stock="{ row }"><StatusDot v-bind="stockState(row)" /></template>
      <template #cell-badge="{ row }">
        <span class="whitespace-nowrap text-b-ink2">{{
          row.badge ? humanize(row.badge) : '—'
        }}</span>
      </template>
      <template #cell-price="{ row }">
        <span class="font-mono text-[13px] font-medium">{{ fmtPrice(row.price) }}</span>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end gap-1 max-sm:-ml-2 max-sm:justify-start">
          <button type="button" class="btn-icon" aria-label="Edit" @click="openEdit(row)">
            <AppIcon icon="edit_outline" size="17" />
          </button>
          <button
            type="button"
            class="btn-icon hover:!text-st-danger"
            aria-label="Delete"
            @click="confirmDelete(row)"
          >
            <AppIcon icon="delete_outline" size="17" />
          </button>
        </div>
      </template>
    </DataTable>

    <nav
      v-if="!shop.error && shop.total > 0"
      aria-label="Pages"
      class="mt-3 flex flex-wrap items-center justify-between gap-3"
    >
      <span class="font-mono text-[12px] text-b-muted">{{ pageRangeLabel }}</span>
      <div v-if="shop.pages > 1" class="flex items-center gap-1">
        <button
          type="button"
          class="btn btn-sm"
          :disabled="shop.page <= 1"
          @click="goToPage(shop.page - 1)"
        >
          <AppIcon icon="chevron_left" size="16" /> Prev
        </button>
        <template v-for="(n, i) in pageNumbers" :key="i">
          <button
            v-if="n"
            type="button"
            class="pick min-w-8 justify-center font-mono"
            :aria-pressed="n === shop.page"
            @click="goToPage(n)"
          >
            {{ n }}
          </button>
          <span v-else class="px-1 text-b-muted">…</span>
        </template>
        <button
          type="button"
          class="btn btn-sm"
          :disabled="shop.page >= shop.pages"
          @click="goToPage(shop.page + 1)"
        >
          Next <AppIcon icon="chevron_right" size="16" />
        </button>
      </div>
    </nav>

    <!-- ── Create / Edit dialog ──────────────────────────────────────────────── -->
    <!-- A click beside it doesn't throw the form away; Escape closes it -->
    <VDialog
      :model-value="showDialog"
      persistent
      scrollable
      max-width="640"
      aria-labelledby="product-dialog-title"
      @keydown.esc="onDialogEscape"
    >
      <VCard>
        <header class="flex items-center justify-between gap-3 px-5 pt-4 pb-3">
          <h2 id="product-dialog-title" class="display text-[17px] font-semibold text-b-ink">
            {{ editingId ? 'Edit product' : 'New product' }}
          </h2>
          <VBtn
            icon
            variant="text"
            size="small"
            aria-label="Close"
            :disabled="submitting"
            @click="closeDialog"
          >
            <AppIcon icon="close" size="18" />
          </VBtn>
        </header>
        <div class="overflow-y-auto px-5">
          <form id="product-form" class="flex flex-col gap-4 pt-1 pb-5" @submit.prevent="submit">
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4 sm:gap-3">
              <div>
                <label class="field-label" for="product-sku">SKU</label>
                <VTextField
                  id="product-sku"
                  v-model="form.sku"
                  density="compact"
                  hide-details="auto"
                  class="mono-input"
                  :error-messages="errors.sku"
                  placeholder="TL-MCU-001"
                />
              </div>
              <div>
                <label class="field-label" for="product-category">Category</label>
                <VSelect
                  id="product-category"
                  v-model="form.category"
                  :items="CATEGORY_OPTIONS"
                  item-title="label"
                  density="compact"
                  hide-details="auto"
                  :error-messages="errors.category"
                />
              </div>
            </div>

            <div>
              <label class="field-label" for="product-name">Name</label>
              <VTextField
                id="product-name"
                v-model="form.name"
                density="compact"
                hide-details="auto"
                :error-messages="errors.name"
                placeholder="ESP32-S3 DevKit"
              />
            </div>

            <div>
              <label class="field-label" for="product-description">Description</label>
              <VTextarea
                id="product-description"
                v-model="form.description"
                rows="3"
                density="compact"
                hide-details="auto"
                :error-messages="errors.description"
                placeholder="Short product blurb…"
              />
            </div>

            <!-- Images -->
            <div>
              <div class="flex items-center justify-between mb-1.5">
                <p class="field-label !mb-0">Images</p>
                <button type="button" class="link text-[13px]" @click="showImagePicker = true">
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
                    class="size-16 rounded-brand border border-b-border object-cover"
                  />
                  <span
                    v-if="idx === 0"
                    class="pointer-events-none absolute bottom-0.5 left-0.5 rounded-chip bg-b-card px-1.5 py-0.5 text-[11px] font-medium leading-none text-b-ink"
                    >Hero</span
                  >
                  <button
                    type="button"
                    class="absolute -right-2 -top-2 grid size-6 place-items-center rounded-full border border-b-border2 bg-b-card text-b-ink2 hover:text-st-danger"
                    :aria-label="`Remove ${asset.original_name}`"
                    @click="removeImage(idx)"
                  >
                    <AppIcon icon="close" size="14" />
                  </button>
                </div>
              </div>
              <p v-else class="text-[13px] text-b-muted">
                No images — click "Add from library" to pick images.
              </p>
              <p v-if="errors.image_ids" class="mt-1 text-[12.5px] text-st-danger">
                {{ errors.image_ids }}
              </p>
            </div>

            <div>
              <label class="field-label" for="product-tags">Tags</label>
              <VCombobox
                id="product-tags"
                v-model="form.tags"
                multiple
                chips
                closable-chips
                :delimiters="[',']"
                density="compact"
                hide-details="auto"
                class="mono-input"
                :error-messages="errors.tags"
                placeholder="Add tag and press Enter"
              />
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 sm:gap-3">
              <div>
                <label class="field-label" for="product-price">Price (USD)</label>
                <VNumberInput
                  id="product-price"
                  v-model="form.price"
                  prefix="$"
                  :min="0"
                  :precision="2"
                  decimal-separator="."
                  control-variant="hidden"
                  density="compact"
                  hide-details="auto"
                  :error-messages="errors.price"
                />
              </div>
              <div>
                <label class="field-label" for="product-stock">Stock status</label>
                <VSelect
                  id="product-stock"
                  v-model="form.stock"
                  :items="STOCK_OPTIONS"
                  item-title="label"
                  density="compact"
                  hide-details="auto"
                />
              </div>
              <div>
                <label class="field-label" for="product-stock-count">Stock count</label>
                <VNumberInput
                  id="product-stock-count"
                  v-model="form.stock_count"
                  :min="0"
                  :disabled="form.stock !== 'low'"
                  control-variant="hidden"
                  density="compact"
                  hide-details="auto"
                  placeholder="e.g. 7"
                  :error-messages="errors.stock_count"
                />
              </div>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 sm:gap-3">
              <div class="sm:col-span-2">
                <label class="field-label" for="product-badge">Badge</label>
                <VSelect
                  id="product-badge"
                  v-model="form.badge"
                  :items="BADGE_OPTIONS"
                  item-title="label"
                  clearable
                  density="compact"
                  hide-details="auto"
                />
              </div>
              <div>
                <label class="field-label" for="product-savings">Bundle saves $</label>
                <VNumberInput
                  id="product-savings"
                  v-model="form.bundle_savings"
                  :min="0"
                  :disabled="form.badge !== 'bundle_savings'"
                  control-variant="hidden"
                  density="compact"
                  hide-details="auto"
                  placeholder="9"
                  :error-messages="errors.bundle_savings"
                />
              </div>
            </div>

            <div>
              <label class="field-label" for="product-tutorials">Linked tutorial slugs</label>
              <VCombobox
                id="product-tutorials"
                v-model="form.tutorial_paths"
                multiple
                chips
                closable-chips
                :delimiters="[',']"
                density="compact"
                hide-details="auto"
                class="mono-input"
                :error-messages="errors.tutorial_paths"
                placeholder="realtime-mqtt-vue3, edge-buffering"
              />
            </div>
          </form>
        </div>
        <footer class="flex justify-end gap-2 border-t border-b-border px-5 py-3">
          <VBtn variant="text" color="var(--b-ink)" :disabled="submitting" @click="closeDialog"
            >Cancel</VBtn
          >
          <VBtn type="submit" form="product-form" color="primary" :loading="submitting">{{
            editingId ? 'Save changes' : 'Create product'
          }}</VBtn>
        </footer>
      </VCard>
    </VDialog>

    <AssetPickerDialog
      v-model="showImagePicker"
      :types="['image']"
      :multiple="true"
      purpose="product"
      @select-multiple="onImagesSelected"
    />
  </AdminLayout>
</template>

<style scoped>
.mono-input :deep(input),
.mono-input :deep(.v-chip) {
  font-family: var(--font-mono);
}
</style>
