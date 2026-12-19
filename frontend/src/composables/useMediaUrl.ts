/**
 * Returns the /media/{id} URL of an asset. /media/ is public, so the URL
 * carries no token (one in a URL ends up in logs and in copied links).
 */
export function useMediaUrl() {
  function mediaUrl(assetId: string | null | undefined, variant = 'optimized'): string | null {
    if (!assetId) return null
    return `/media/${assetId}?variant=${variant}`
  }

  return { mediaUrl }
}
