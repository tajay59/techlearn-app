import { ref } from 'vue'
import api from '@/composables/useApi'
import { allPages } from '@/utils/paging'
import { useAuthStore } from '@/stores/auth'
import { uploadErrorMessage } from '@/utils/apiError'

export class TranscodeTimeoutError extends Error {
  assetId: string
  constructor(assetId: string) {
    super('Transcode timed out')
    this.assetId = assetId
  }
}

// The most an admin can allow; the server refuses what is over the limit set now
export const VIDEO_MAX_MB = 590
export const IMAGE_MAX_MB = 20

export interface Asset {
  id: string
  filename: string
  original_name: string
  mime_type: string
  asset_type: 'image' | 'video' | 'pdf' | string
  size_bytes: number
  optimized_size_bytes: number | null
  transcode_status: 'n_a' | 'pending' | 'processing' | 'ready' | 'failed' | string
  transcode_progress: number | null
  transcode_codec: string | null
  error_message: string | null
  thumbnail_path?: string | null
  uploaded_at: string
  uploaded_by: string
  alt_text: string
  public_url?: string
  tags?: string[]
  image_width?: number | null
  image_height?: number | null
  ref_count?: number
  focal_x?: number | null
  focal_y?: number | null
  purpose?: 'general' | 'product' | 'tutorial' | string
}

export function fmtSize(bytes: number | null | undefined): string {
  if (!bytes) return ''
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function fmtAge(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime()
  const m = Math.floor(diff / 60_000)
  if (m < 1) return 'just now'
  if (m < 60) return `${m}m ago`
  const h = Math.floor(m / 60)
  if (h < 24) return `${h}h ago`
  const d = Math.floor(h / 24)
  if (d < 7) return `${d}d ago`
  return new Date(iso).toLocaleDateString()
}

/**
 * The /media/ URL of an asset. /media/ is public (asset-svc main.py), so the
 * URL never carries a token: one in a URL ends up in logs and in copied links.
 */
export function mediaUrl(assetId: string, variant = 'optimized'): string {
  return `/media/${assetId}?variant=${variant}`
}

export function useAssets() {
  const assets = ref<Asset[]>([])
  const loading = ref(false)
  const uploading = ref(false)
  const uploadProgress = ref(0)
  const uploadFileName = ref('')
  const nextCursor = ref<string | null>(null)
  const hasMore = ref(false)
  const total = ref(0)

  let _currentXhr: XMLHttpRequest | null = null

  function cancelUpload() {
    _currentXhr?.abort()
    _currentXhr = null
    uploading.value = false
    uploadProgress.value = 0
    uploadFileName.value = ''
  }

  interface FetchOpts {
    cursor?: string | null
    type?: string | null
    q?: string | null
    sort?: string | null
    tag?: string | null
    purpose?: string | null
  }

  let newest = 0 // the last list asked for: an older answer that comes late is dropped

  async function fetchPage(opts: FetchOpts & { reset?: boolean } = {}) {
    const mine = ++newest
    if (!opts.cursor) {
      assets.value = []
      nextCursor.value = null
    }
    loading.value = true
    try {
      const params: Record<string, string | number> = { per_page: 50 }
      if (opts.cursor) params.cursor = opts.cursor
      if (opts.type && opts.type !== 'all') params.type = opts.type
      if (opts.q?.trim()) params.q = opts.q.trim()
      if (opts.sort && opts.sort !== 'newest') params.sort = opts.sort
      if (opts.tag?.trim()) params.tag = opts.tag.trim()
      if (opts.purpose?.trim()) params.purpose = opts.purpose.trim()

      const res = await api.get('/assets', { params })
      if (mine !== newest) return
      const items: Asset[] = res.data.data
      const meta: { total: number; next_cursor: string | null } = res.data.meta
      if (opts.cursor) {
        assets.value = [...assets.value, ...items]
      } else {
        assets.value = items
      }
      nextCursor.value = meta.next_cursor
      hasMore.value = !!meta.next_cursor
      total.value = meta.total
    } catch (err) {
      if (mine === newest) throw err
    } finally {
      if (mine === newest) loading.value = false
    }
  }

  async function fetchAssets(opts: FetchOpts = {}) {
    await fetchPage({ ...opts, cursor: null })
  }

  async function fetchMore(opts: FetchOpts = {}) {
    if (!nextCursor.value || loading.value) return
    await fetchPage({ ...opts, cursor: nextCursor.value, sort: opts.sort })
  }

  async function addToList(id: string) {
    try {
      const { data } = await api.get<Asset>(`/assets/${id}`)
      assets.value = [data, ...assets.value.filter(a => a.id !== id)]
    } catch {
      /* it is there the next time the list is fetched */
    }
  }

  async function uploadAsset(file: File): Promise<Asset> {
    uploading.value = true
    uploadProgress.value = 0
    uploadFileName.value = file.name
    const token = await useAuthStore().freshToken()

    return new Promise((resolve, reject) => {
      const form = new FormData()
      form.append('file', file)

      const xhr = new XMLHttpRequest()
      _currentXhr = xhr
      xhr.open('POST', '/api/v1/assets')
      if (token) {
        xhr.setRequestHeader('Authorization', `Bearer ${token}`)
      }

      xhr.upload.onprogress = e => {
        if (e.lengthComputable) {
          uploadProgress.value = Math.round((e.loaded / e.total) * 100)
        }
      }

      xhr.onload = async () => {
        _currentXhr = null
        if (xhr.status === 200 || xhr.status === 202) {
          try {
            const body = JSON.parse(xhr.responseText)
            const asset_id = body?.asset_id
            uploadProgress.value = 100
            const asset = await pollUntilReady(asset_id)
            assets.value = [asset, ...assets.value.filter(a => a.id !== asset_id)]
            resolve(asset)
          } catch (e) {
            // Stored, only not converted yet: list it, so that it can be used
            if (e instanceof TranscodeTimeoutError) await addToList(e.assetId)
            reject(e)
          } finally {
            uploading.value = false
          }
        } else {
          uploading.value = false
          reject(new XhrError(uploadErrorMessage(xhr.responseText) ?? 'Upload failed', xhr.status))
        }
      }

      xhr.onerror = () => {
        _currentXhr = null
        uploading.value = false
        reject(new XhrError('Network error', 0))
      }

      xhr.onabort = () => {
        _currentXhr = null
        uploading.value = false
        reject(new XhrError('Upload cancelled', -1))
      }

      xhr.send(form)
    })
  }

  async function deleteAsset(id: string, force = false): Promise<void> {
    await api.delete(`/assets/${id}${force ? '?force=true' : ''}`)
    assets.value = assets.value.filter(a => a.id !== id)
    total.value = Math.max(0, total.value - 1)
  }

  async function registerRef(
    assetId: string,
    tutorialId: string,
    blockId: string,
    field = '',
  ): Promise<void> {
    await api.post(`/assets/${assetId}/ref`, { tutorial_id: tutorialId, block_id: blockId, field })
  }

  async function restoreAsset(id: string): Promise<void> {
    await api.post(`/assets/${id}/restore`)
  }

  const trashAssets = ref<Asset[]>([])

  async function fetchTrash(): Promise<void> {
    trashAssets.value = await allPages<Asset>('/assets/trash')
  }

  async function fetchAllTags(): Promise<string[]> {
    const res = await api.get('/assets/tags')
    return res.data.tags ?? []
  }

  async function addTag(id: string, tag: string): Promise<void> {
    await api.post(`/assets/${id}/tags`, { tag })
    const idx = assets.value.findIndex(a => a.id === id)
    if (idx >= 0) {
      const cur = assets.value[idx].tags ?? []
      if (!cur.includes(tag)) {
        assets.value[idx] = { ...assets.value[idx], tags: [...cur, tag] }
      }
    }
  }

  async function removeTag(id: string, tag: string): Promise<void> {
    await api.delete(`/assets/${id}/tags/${encodeURIComponent(tag)}`)
    const idx = assets.value.findIndex(a => a.id === id)
    if (idx >= 0) {
      assets.value[idx] = {
        ...assets.value[idx],
        tags: (assets.value[idx].tags ?? []).filter(t => t !== tag),
      }
    }
  }

  async function patchAsset(
    id: string,
    data: {
      alt_text?: string
      original_name?: string
      focal_x?: number
      focal_y?: number
      purpose?: string
    },
  ): Promise<void> {
    await api.patch(`/assets/${id}`, data)
    const idx = assets.value.findIndex(a => a.id === id)
    if (idx >= 0) assets.value[idx] = { ...assets.value[idx], ...data }
  }

  async function retryTranscode(id: string): Promise<void> {
    await api.post(`/assets/${id}/retry-transcode`)
    const idx = assets.value.findIndex(a => a.id === id)
    if (idx >= 0) {
      assets.value[idx] = {
        ...assets.value[idx],
        transcode_status: 'pending',
        transcode_progress: null,
        error_message: null,
      }
    }
  }

  return {
    assets,
    loading,
    uploading,
    uploadProgress,
    uploadFileName,
    nextCursor,
    hasMore,
    total,
    trashAssets,
    fetchAssets,
    fetchPage,
    fetchMore,
    fetchTrash,
    uploadAsset,
    deleteAsset,
    cancelUpload,
    patchAsset,
    retryTranscode,
    registerRef,
    restoreAsset,
    addTag,
    removeTag,
    fetchAllTags,
  }
}

class XhrError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

async function pollUntilReady(assetId: string): Promise<Asset> {
  const DONE = new Set(['n_a', 'ready', 'failed'])
  const MAX_MS = 5 * 60 * 1_000
  let delay = 1_000
  const start = Date.now()

  while (Date.now() - start < MAX_MS) {
    await new Promise(r => setTimeout(r, delay))
    delay = Math.min(delay * 2, 8_000)
    try {
      const res = await api.get(`/assets/${assetId}/status`)
      if (DONE.has(res.data.transcode_status)) {
        const full = await api.get(`/assets/${assetId}`)
        return full.data
      }
    } catch {
      /* retry */
    }
  }
  throw new TranscodeTimeoutError(assetId)
}
