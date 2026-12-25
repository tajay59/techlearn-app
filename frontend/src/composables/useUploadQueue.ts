// Files on their way to the asset library, one at a time, with their progress.
import { computed, ref } from 'vue'
import api from '@/composables/useApi'
import { type Asset, IMAGE_MAX_MB, VIDEO_MAX_MB } from '@/composables/useAssets'
import { useAuthStore } from '@/stores/auth'
import { uploadErrorMessage } from '@/utils/apiError'

export type QueueStatus = 'pending' | 'uploading' | 'transcoding' | 'done' | 'error' | 'cancelled'

export interface QueueRow {
  id: string // local uuid for v-for key
  file: File
  status: QueueStatus
  progress: number // 0-100 upload progress
  error?: string
  asset?: Asset
}

/** `onReady` gets each file once it is stored and, if it is a video, converted. */
export function useUploadQueue(onReady: (asset: Asset) => void) {
  const auth = useAuthStore()

  const uploadQueue = ref<QueueRow[]>([])
  const queueRunning = ref(false)
  const queueOpen = ref(false)

  const uploading = computed(() =>
    uploadQueue.value.some(r => r.status === 'uploading' || r.status === 'transcoding'),
  )
  const queueHasItems = computed(() => uploadQueue.value.length > 0)

  let _queueXhr: XMLHttpRequest | null = null

  function queueRowId() {
    return Math.random().toString(36).slice(2)
  }

  function validateFile(file: File): string | null {
    const mb = file.size / (1024 * 1024)
    if (file.type.startsWith('video/') && mb > VIDEO_MAX_MB)
      return `Exceeds ${VIDEO_MAX_MB} MB video limit`
    if (file.type.startsWith('image/') && mb > IMAGE_MAX_MB)
      return `Exceeds ${IMAGE_MAX_MB} MB image limit`
    return null
  }

  function addToQueue(files: FileList | File[] | null) {
    if (!files || files.length === 0) return
    const arr = Array.from(files)
    for (const file of arr) {
      const err = validateFile(file)
      uploadQueue.value.push({
        id: queueRowId(),
        file,
        status: err ? 'error' : 'pending',
        progress: 0,
        error: err ?? undefined,
      })
    }
    queueOpen.value = true
    if (!queueRunning.value) processQueue()
  }

  async function processQueue() {
    queueRunning.value = true
    while (true) {
      const row = uploadQueue.value.find(r => r.status === 'pending')
      if (!row) break
      row.status = 'uploading'
      row.progress = 0

      try {
        const asset = await xhrUpload(row)
        row.asset = asset
        row.status = 'done'
        row.progress = 100
        onReady(asset)
      } catch (e: any) {
        if (e?.message === 'cancelled') {
          row.status = 'cancelled'
        } else {
          row.status = 'error'
          row.error = e?.message ?? 'Upload failed'
        }
      }
    }
    queueRunning.value = false
  }

  async function xhrUpload(row: QueueRow): Promise<Asset> {
    const token = await auth.freshToken()
    return new Promise((resolve, reject) => {
      const form = new FormData()
      form.append('file', row.file)

      const xhr = new XMLHttpRequest()
      _queueXhr = xhr
      xhr.open('POST', '/api/v1/assets')
      if (token) {
        xhr.setRequestHeader('Authorization', `Bearer ${token}`)
      }

      xhr.upload.onprogress = e => {
        if (e.lengthComputable) {
          row.progress = Math.round((e.loaded / e.total) * 100)
          if (row.progress === 100) row.status = 'transcoding'
        }
      }

      xhr.onload = async () => {
        _queueXhr = null
        if (xhr.status === 200 || xhr.status === 202) {
          try {
            const body = JSON.parse(xhr.responseText)
            const asset = await pollUntilAssetReady(body.asset_id)
            resolve(asset)
          } catch (e: any) {
            reject(e)
          }
        } else {
          reject(new Error(uploadErrorMessage(xhr.responseText) ?? `HTTP ${xhr.status}`))
        }
      }

      xhr.onerror = () => {
        _queueXhr = null
        reject(new Error('Network error'))
      }
      xhr.onabort = () => {
        _queueXhr = null
        reject(new Error('cancelled'))
      }
      xhr.send(form)
    })
  }

  async function pollUntilAssetReady(assetId: string): Promise<Asset> {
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
    throw new Error('Transcode timed out')
  }

  function cancelCurrentUpload() {
    _queueXhr?.abort()
  }

  function clearDoneRows() {
    uploadQueue.value = uploadQueue.value.filter(
      r => r.status === 'pending' || r.status === 'uploading' || r.status === 'transcoding',
    )
  }

  return {
    uploadQueue,
    queueOpen,
    uploading,
    queueHasItems,
    addToQueue,
    cancelCurrentUpload,
    clearDoneRows,
  }
}
