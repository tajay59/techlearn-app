// How the asset library names a file's kind, state and size.
import { fmtSize, type Asset } from '@/composables/useAssets'

export function typeLabel(asset: Asset): string {
  if (asset.asset_type === 'image') return 'IMG'
  if (asset.asset_type === 'video') return 'VID'
  if (asset.asset_type === 'pdf') return 'PDF'
  return asset.asset_type.toUpperCase()
}

export interface AssetState {
  label: string
  tone: 'ok' | 'warn' | 'bad' | 'info'
}

/** How far the server is with a file, if there is something to say. */
export function assetState(asset: Asset): AssetState | null {
  if (asset.asset_type === 'image')
    return asset.optimized_size_bytes ? { label: 'OPTIMISED', tone: 'ok' } : null
  if (asset.asset_type !== 'video') return null
  switch (asset.transcode_status) {
    case 'processing':
      return { label: 'TRANSCODING', tone: 'info' }
    case 'pending':
      return { label: 'QUEUED', tone: 'warn' }
    case 'ready':
      return { label: 'OPTIMISED', tone: 'ok' }
    case 'failed':
      return { label: 'FAILED', tone: 'bad' }
    default:
      return null
  }
}

export function assetSubline(asset: Asset): string {
  if (asset.asset_type === 'image') {
    const dims =
      asset.image_width && asset.image_height ? ` · ${asset.image_width}×${asset.image_height}` : ''
    if (asset.optimized_size_bytes)
      return `${fmtSize(asset.size_bytes)} → ${fmtSize(asset.optimized_size_bytes)}${dims}`
    return `${fmtSize(asset.size_bytes)}${dims}`
  }
  if (asset.asset_type === 'video') {
    if (asset.transcode_status === 'failed') return asset.error_message ?? 'unsupported codec'
    if (asset.transcode_status === 'pending') return 'awaiting worker'
    return fmtSize(asset.size_bytes)
  }
  if (asset.asset_type === 'pdf') return fmtSize(asset.size_bytes)
  return ''
}

export const usedIn = (count: number) => `Used in ${count} tutorial${count !== 1 ? 's' : ''}`
