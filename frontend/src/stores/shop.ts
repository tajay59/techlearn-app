import { defineStore } from 'pinia'
import api from '@/composables/useApi'
import type { Product, ProductPayload, WarehouseStats, CategoryCounts } from '@/types/shop'

export interface FetchParams {
  page?:             number
  page_size?:        number
  category?:         string | null
  stock?:            string | null
  q?:                string | null
  sort?:             string
  in_stock_only?:    boolean
  used_in_tutorial?: boolean
  has_bundle?:       boolean
}

export interface ProductPage {
  items:     Product[]
  total:     number
  page:      number
  page_size: number
  pages:     number
}

interface State {
  products:    Product[]
  warehouse:   WarehouseStats | null
  categories:  CategoryCounts
  // pagination
  page:        number
  pageSize:    number
  total:       number
  pages:       number
  // status
  loading:     boolean
  loaded:      boolean
  error:       string | null
}

// Single AbortController shared across fetchPage calls — cancelled before each new request
let _abortCtrl: AbortController | null = null

export const useShopStore = defineStore('shop', {
  state: (): State => ({
    products:   [],
    warehouse:  null,
    categories: { all: 0 },
    page:       1,
    pageSize:   20,
    total:      0,
    pages:      1,
    loading:    false,
    loaded:     false,
    error:      null,
  }),

  getters: {
    byId:  (state) => (id: string)  => state.products.find(p => p.id === id)   ?? null,
    bySku: (state) => (sku: string) => state.products.find(p => p.sku === sku) ?? null,
  },

  actions: {
    async fetchPage(params: FetchParams = {}): Promise<void> {
      // Cancel any in-flight request before issuing a new one
      _abortCtrl?.abort()
      _abortCtrl = new AbortController()

      this.loading = true
      this.error   = null

      const query: Record<string, string | number | boolean> = {
        page:      params.page      ?? this.page,
        page_size: params.page_size ?? this.pageSize,
        sort:      params.sort      ?? 'featured',
      }
      if (params.category && params.category !== 'all') query.category          = params.category
      if (params.stock     && params.stock     !== 'all') query.stock            = params.stock
      if (params.q?.trim())                               query.q                = params.q.trim()
      if (params.in_stock_only)                           query.in_stock_only    = true
      if (params.used_in_tutorial)                        query.used_in_tutorial = true
      if (params.has_bundle)                              query.has_bundle       = true

      try {
        const res = await api.get<ProductPage>('/shop/products', {
          params: query,
          signal: _abortCtrl.signal,
        })
        const data        = res.data
        this.products     = data.items  ?? []
        this.page         = data.page
        this.pageSize     = data.page_size
        this.total        = data.total
        this.pages        = data.pages
        this.loaded       = true
      } catch (err: any) {
        // Ignore abort errors — they're intentional cancellations
        if (err?.code === 'ERR_CANCELED' || err?.name === 'AbortError' || err?.name === 'CanceledError') return
        this.error = err?.response?.data?.detail ?? 'Failed to load products'
      } finally {
        this.loading = false
      }
    },

    // Convenience: fetch warehouse + category counts alongside a page fetch
    async fetchAll(params: FetchParams = { page: 1 }): Promise<void> {
      await Promise.all([
        this.fetchPage(params),
        this.refreshCounts(),
      ])
    },

    async create(payload: ProductPayload): Promise<Product> {
      const res = await api.post<Product>('/shop/products', payload)
      // Refresh current page so totals and order stay correct
      await this.fetchPage({ page: this.page })
      await this.refreshCounts()
      return res.data
    },

    async update(id: string, payload: Partial<ProductPayload>): Promise<Product> {
      const res = await api.put<Product>(`/shop/products/${id}`, payload)
      this.products = this.products.map(p => p.id === id ? res.data : p)
      await this.refreshCounts()
      return res.data
    },

    async remove(id: string): Promise<void> {
      await api.delete(`/shop/products/${id}`)
      // If we deleted the last item on a non-first page, go back one page
      const targetPage = this.products.length === 1 && this.page > 1
        ? this.page - 1
        : this.page
      await this.fetchPage({ page: targetPage })
      await this.refreshCounts()
    },

    async refreshCounts(): Promise<void> {
      try {
        const [warehouseRes, categoriesRes] = await Promise.all([
          api.get<WarehouseStats>('/shop/warehouse'),
          api.get<CategoryCounts>('/shop/categories'),
        ])
        this.warehouse  = warehouseRes.data
        this.categories = categoriesRes.data
      } catch { /* non-fatal */ }
    },
  },
})
