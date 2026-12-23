<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useThemeStore } from '@/stores/theme'
import { useFontPairingStore } from '@/stores/fontPairing'
import api from '@/composables/useApi'
import { loadAllFonts } from '@/utils/tutorialFonts'
import type { ThemeConfig } from '@/types/theme'
import { FONT_OPTIONS } from '@/composables/useBlockPanel'
import AdminLayout from '@/components/admin/AdminLayout.vue'
import SimulationSitesPanel from '@/components/admin/SimulationSitesPanel.vue'
import { MEDIA_POSITIONS, slideButton, slideSku, slideTutorialSlug } from '@/utils/bannerTargets'
import { apiErrorMessage } from '@/utils/apiError'

const themeStore = useThemeStore()

// ── Tab ────────────────────────────────────────────────────────────────────────

const activeTab = ref<'theme' | 'banners' | 'font-pairings' | 'simulation-sites'>('theme')

// ── Theme ──────────────────────────────────────────────────────────────────────

const theme = ref<ThemeConfig>({
  brand_primary: '#133250',
  brand_secondary: '#34a853',
  brand_accent: '#fbbc04',
  background: '#ffffff',
  surface: '#f8f9fa',
  text_primary: '#202124',
  text_secondary: '#5f6368',
  font_family: 'Inter',
  font_key: 'inter-tight',
  border_radius: '8px',
  border_radius_px: 8,
  hero_bg: '#1a1a2e',
  code_theme: 'tomorrow',
})

const siteSettings = ref({
  site_name: '',
  site_description: '',
  open_registration: true,
  video_max_upload_mb: 500,
})

// ── Banner editor ──────────────────────────────────────────────────────────────

interface BannerSlide {
  id: string
  kind: 'tutorial' | 'product'
  eyebrow: string
  tag: string
  title: string
  desc: string
  cta: string
  href: string
  meta: string
  accentDot: string
  media_url: string | null
  media_type: 'image' | 'video' | null
  media_position?: 'top' | 'center' | 'bottom' | null
}

const banners = ref<BannerSlide[]>([])
const savedBanners = ref<string>('') // JSON snapshot for dirty check
const bannerIndex = ref(0)
const bannerPaused = ref(false)
const bannerUploading = ref(false)
const bannerDragOver = ref(false)
const bannerMediaErr = ref<string | null>(null)
const bannerFileInput = ref<HTMLInputElement | null>(null)
// Local object-URL previews keyed by slide id — used immediately after drop
const bannerPreview = ref<Record<string, string>>({})
let bannerTimer: number | undefined
// The slide whose "Browse files" or "Replace" was clicked. The carousel can move
// on while the file window is open, so the file goes to this slide, not to the
// one on show when it arrives. Set only while the window is open.
const bannerPickId = ref<string | null>(null)
const bannerEditor = ref<HTMLElement | null>(null)

const isBannerDirty = computed(() => JSON.stringify(banners.value) !== savedBanners.value)

// The carousel stays on a slide that is being edited.
function bannerBusy(): boolean {
  if (bannerPickId.value || bannerUploading.value || bannerDragOver.value) return true
  const el = document.activeElement
  return (
    el instanceof HTMLElement &&
    !!bannerEditor.value?.contains(el) &&
    (el.isContentEditable || (el instanceof HTMLInputElement && el.type !== 'file'))
  )
}

function bannerStart() {
  bannerStop()
  if (!bannerPaused.value && banners.value.length > 0)
    bannerTimer = window.setInterval(() => {
      if (bannerBusy()) return
      bannerIndex.value = (bannerIndex.value + 1) % banners.value.length
    }, 6500)
}
function bannerStop() {
  if (bannerTimer) clearInterval(bannerTimer)
}
function bannerGo(n: number) {
  bannerIndex.value = n
  bannerStart()
}

const slide = computed<BannerSlide | null>(() => banners.value[bannerIndex.value] ?? null)

// What the home page will do with this slide: it leaves out one whose tutorial
// isn't published or whose part the shop doesn't list (utils/bannerTargets).
const slideTarget = ref<{ state: 'checking' | 'ok' | 'missing' | 'unknown'; text: string }>({
  state: 'checking',
  text: '',
})
let shopSkus: Promise<Set<string> | null> | null = null

async function checkSlideTarget(s: BannerSlide | null) {
  if (!s) return
  slideTarget.value = { state: 'checking', text: '' }
  let next: typeof slideTarget.value
  if (s.kind === 'product') {
    const sku = slideSku(s)
    shopSkus ??= api
      .get<{ items: { sku: string }[] }>('/shop/products', { params: { page: 1, page_size: 100 } })
      .then(r => new Set(r.data.items.map(p => p.sku)))
      .catch(() => null)
    const skus = await shopSkus
    next = !skus
      ? { state: 'unknown', text: 'The shop could not be checked.' }
      : skus.has(sku)
        ? { state: 'ok', text: `Links to part ${sku} in the shop.` }
        : {
            state: 'missing',
            text: `The shop has no part ${sku || '(none given)'}, so the home page leaves this slide out. Set the part number in the link (/shop?sku=…) or the tag.`,
          }
  } else {
    const slug = slideTutorialSlug(s)
    if (!slug) {
      next = { state: 'ok', text: `Links to ${s.href || '/learn'}.` }
    } else {
      try {
        await api.get(`/tutorials/by-slug/${slug}`)
        next = { state: 'ok', text: `Links to the published tutorial /tutorial/${slug}.` }
      } catch (e) {
        next =
          (e as { response?: { status?: number } }).response?.status === 404
            ? {
                state: 'missing',
                text: `No published tutorial has the address ${slug}, so the home page leaves this slide out until it is published.`,
              }
            : { state: 'unknown', text: 'The tutorial could not be checked.' }
      }
    }
  }
  if (slide.value === s || slide.value?.id === s.id) slideTarget.value = next
}
watch(
  () => slide.value && [slide.value.id, slide.value.kind, slide.value.href, slide.value.tag],
  () => checkSlideTarget(slide.value),
  { immediate: true },
)

function patchSlide(patch: Partial<BannerSlide>, id = slide.value?.id) {
  const idx = banners.value.findIndex(b => b.id === id)
  if (idx === -1) return
  banners.value[idx] = { ...banners.value[idx], ...patch }
}

async function uploadBannerMedia(file: File, slideId = slide.value?.id) {
  if (bannerUploading.value || !slideId) return
  bannerMediaErr.value = null
  const isImage = file.type.startsWith('image/')
  const isVideo = file.type.startsWith('video/')
  if (!isImage && !isVideo) {
    bannerMediaErr.value = 'Only image or video files are supported'
    return
  }
  const media_type: 'image' | 'video' = isImage ? 'image' : 'video'

  // Optimistic local preview — mark dirty immediately so save button appears
  const objectUrl = URL.createObjectURL(file)
  bannerPreview.value[slideId] = objectUrl
  // Patch with a placeholder so isBannerDirty fires right away
  patchSlide({ media_type, media_url: null }, slideId)

  bannerUploading.value = true
  try {
    const form = new FormData()
    form.append('file', file)
    const res = await api.post<{ asset_id: string; public_url: string; status: string }>(
      '/assets',
      form,
    )
    const media_url = res.data.public_url ?? `/media/${res.data.asset_id}`
    patchSlide({ media_url, media_type }, slideId)
  } catch (err) {
    console.error('[banner upload]', err)
    bannerMediaErr.value = 'Upload failed — please try again'
    // Roll back optimistic patch
    patchSlide({ media_url: null, media_type: null }, slideId)
    URL.revokeObjectURL(bannerPreview.value[slideId])
    delete bannerPreview.value[slideId]
  } finally {
    bannerUploading.value = false
  }
}

function onBannerDrop(e: DragEvent) {
  e.preventDefault()
  bannerDragOver.value = false
  const file = e.dataTransfer?.files?.[0]
  if (file) uploadBannerMedia(file)
}

function pickBannerFile() {
  bannerPickId.value = slide.value?.id ?? null
  bannerFileInput.value?.click()
}

function onBannerFileChange(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  const slideId = bannerPickId.value ?? undefined
  bannerPickId.value = null
  input.value = '' // so the same file can be chosen again, for another slide
  if (file) uploadBannerMedia(file, slideId)
}

function clearBannerMedia() {
  const slideId = banners.value[bannerIndex.value]?.id
  if (slideId && bannerPreview.value[slideId]) {
    URL.revokeObjectURL(bannerPreview.value[slideId])
    delete bannerPreview.value[slideId]
  }
  patchSlide({ media_url: null, media_type: null })
}

// ── Shared ─────────────────────────────────────────────────────────────────────

const loading = ref(true)
const saving = ref(false)
const bannerSaving = ref(false)
const toast = ref<{ msg: string; type: 'ok' | 'err' } | null>(null)

function showToast(msg: string, type: 'ok' | 'err') {
  toast.value = { msg, type }
  setTimeout(() => {
    toast.value = null
  }, 3000)
}

onMounted(async () => {
  loadAllFonts()
  pairingStore.fetchPairs()
  try {
    const [settingsRes, bannersRes] = await Promise.all([
      api.get('/settings'),
      api.get<BannerSlide[]>('/settings/banners'),
    ])
    if (settingsRes.data?.theme) Object.assign(theme.value, settingsRes.data.theme)
    const { site_name, site_description, open_registration, video_max_upload_mb } = settingsRes.data
    if (site_name !== undefined) siteSettings.value.site_name = site_name
    if (site_description !== undefined) siteSettings.value.site_description = site_description
    if (open_registration !== undefined) siteSettings.value.open_registration = open_registration
    if (video_max_upload_mb !== undefined)
      siteSettings.value.video_max_upload_mb = video_max_upload_mb

    banners.value = bannersRes.data
    savedBanners.value = JSON.stringify(bannersRes.data)
    bannerStart()
  } catch {
    /* ignore */
  } finally {
    loading.value = false
  }
})

async function save() {
  saving.value = true
  try {
    await api.put('/settings', { theme: theme.value, ...siteSettings.value })
    themeStore.inject(theme.value)
    showToast('Settings saved', 'ok')
  } catch {
    showToast('Failed to save', 'err')
  } finally {
    saving.value = false
  }
}

async function saveBanners() {
  if (bannerUploading.value) return
  bannerSaving.value = true
  try {
    await api.put('/settings/banners', banners.value)
    savedBanners.value = JSON.stringify(banners.value)
    showToast('Banners saved', 'ok')
  } catch {
    showToast('Failed to save banners', 'err')
  } finally {
    bannerSaving.value = false
  }
}

const colorFields: Array<{ key: keyof ThemeConfig; label: string }> = [
  { key: 'brand_primary', label: 'Brand Primary' },
  { key: 'brand_secondary', label: 'Brand Secondary' },
  { key: 'brand_accent', label: 'Accent' },
  { key: 'background', label: 'Background' },
  { key: 'surface', label: 'Surface' },
  { key: 'text_primary', label: 'Text Primary' },
  { key: 'text_secondary', label: 'Text Secondary' },
  { key: 'hero_bg', label: 'Hero Background' },
]

// ── Font Pairings ──────────────────────────────────────────────────────────────

const pairingStore = useFontPairingStore()
const newPairing = ref({ font_a: '', font_b: '', score: 80 })
const addingPairing = ref(false)
const editScoreMap = ref<Record<string, number>>({})
const deleteConfirm = ref<string | null>(null)
const pairingSaving = ref<Record<string, boolean>>({})

const sortedPairs = computed(() => [...pairingStore.pairs].sort((a, b) => b.score - a.score))

async function addPairing() {
  if (!newPairing.value.font_a || !newPairing.value.font_b) return
  addingPairing.value = true
  try {
    await pairingStore.createPair(
      newPairing.value.font_a,
      newPairing.value.font_b,
      newPairing.value.score,
    )
    newPairing.value = { font_a: '', font_b: '', score: 80 }
    showToast('Pairing added', 'ok')
  } catch (err: any) {
    showToast(apiErrorMessage(err) ?? 'Failed to add pairing', 'err')
  } finally {
    addingPairing.value = false
  }
}

async function saveScore(id: string) {
  const score = editScoreMap.value[id]
  if (score === undefined) return
  pairingSaving.value[id] = true
  try {
    await pairingStore.updatePairScore(id, score)
    delete editScoreMap.value[id]
    showToast('Score updated', 'ok')
  } catch {
    showToast('Failed to update score', 'err')
  } finally {
    delete pairingSaving.value[id]
  }
}

async function deletePairing(id: string) {
  try {
    await pairingStore.deletePair(id)
    deleteConfirm.value = null
    showToast('Pairing removed', 'ok')
  } catch {
    showToast('Failed to delete', 'err')
  }
}

function pairScoreTier(score: number) {
  if (score >= 90) return '#15803d'
  if (score >= 80) return '#1d4ed8'
  if (score >= 70) return '#c2410c'
  return '#6b7280'
}
function pairScoreBg(score: number) {
  if (score >= 90) return '#dcfce7'
  if (score >= 80) return '#dbeafe'
  if (score >= 70) return '#ffedd5'
  return '#f3f4f6'
}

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
  check_circle: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>`,
  error: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>`,
  progress_activity: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-6.219-8.56"/></svg>`,
  save: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></svg>`,
  font_download: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7V4h16v3"/><path d="M9 20h6"/><path d="M12 4v16"/></svg>`,
  delete: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>`,
}
</script>

<template>
  <AdminLayout>
    <!-- ── Main ─────────────────────────────────────────────────────────────── -->
    <div class="flex-1 flex flex-col min-w-0">
      <header class="h-14 bg-white border-b border-gray-200 flex items-center justify-between px-8">
        <h1 class="text-base font-semibold text-gray-900">Platform Settings</h1>
        <div class="flex items-center gap-2">
          <!-- Banner save button — only shows when on banners tab and dirty -->
          <button
            v-if="activeTab === 'banners' && isBannerDirty"
            :disabled="bannerSaving || bannerUploading"
            class="flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm font-medium transition-colors"
            :class="
              bannerSaving || bannerUploading
                ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                : 'bg-blue-600 text-white hover:bg-blue-700'
            "
            @click="saveBanners"
          >
            <span
              v-if="bannerSaving || bannerUploading"
              class="w-4 h-4 flex items-center animate-spin"
              v-html="SVG.progress_activity"
            ></span>
            <span v-else class="w-4 h-4 flex items-center" v-html="SVG.save"></span>
            {{ bannerUploading ? 'Uploading…' : bannerSaving ? 'Saving…' : 'Save banners' }}
          </button>
          <!-- Theme/settings save button — only shows when on theme tab -->
          <button
            v-if="activeTab === 'theme'"
            :disabled="saving || loading"
            class="flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm font-medium transition-colors"
            :class="
              saving
                ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                : 'bg-gray-900 text-white hover:bg-gray-700'
            "
            @click="save"
          >
            <span
              v-if="saving"
              class="w-4 h-4 flex items-center animate-spin"
              v-html="SVG.progress_activity"
            ></span>
            <span v-else class="w-4 h-4 flex items-center" v-html="SVG.save"></span>
            {{ saving ? 'Saving…' : 'Save changes' }}
          </button>
        </div>
      </header>

      <!-- Toast -->
      <Transition name="fade">
        <div
          v-if="toast"
          class="fixed top-5 right-5 z-50 flex items-center gap-2 px-4 py-3 rounded-xl shadow-lg text-sm font-medium"
          :class="toast.type === 'ok' ? 'bg-green-500 text-white' : 'bg-red-500 text-white'"
        >
          <span
            class="w-4 h-4 flex items-center"
            v-html="toast.type === 'ok' ? SVG.check_circle : SVG.error"
          ></span>
          {{ toast.msg }}
        </div>
      </Transition>

      <!-- Tabs -->
      <div class="bg-white border-b border-gray-200 px-8 flex gap-1">
        <button
          class="px-4 py-3 text-sm font-medium border-b-2 transition-colors -mb-px"
          :class="
            activeTab === 'theme'
              ? 'border-blue-600 text-blue-600'
              : 'border-transparent text-gray-500 hover:text-gray-800'
          "
          @click="activeTab = 'theme'"
        >
          Theme & Site
        </button>
        <button
          class="px-4 py-3 text-sm font-medium border-b-2 transition-colors -mb-px flex items-center gap-1.5"
          :class="
            activeTab === 'banners'
              ? 'border-blue-600 text-blue-600'
              : 'border-transparent text-gray-500 hover:text-gray-800'
          "
          @click="activeTab = 'banners'"
        >
          Featured Banners
          <span
            v-if="isBannerDirty"
            class="w-1.5 h-1.5 rounded-full bg-orange-400 shrink-0"
            title="Unsaved changes"
          />
        </button>
        <button
          class="px-4 py-3 text-sm font-medium border-b-2 transition-colors -mb-px flex items-center gap-1.5"
          :class="
            activeTab === 'font-pairings'
              ? 'border-blue-600 text-blue-600'
              : 'border-transparent text-gray-500 hover:text-gray-800'
          "
          @click="activeTab = 'font-pairings'"
        >
          <span class="w-3.5 h-3.5 flex items-center" v-html="SVG.font_download"></span>
          Font Pairings
        </button>
        <button
          class="px-4 py-3 text-sm font-medium border-b-2 transition-colors -mb-px"
          :class="
            activeTab === 'simulation-sites'
              ? 'border-blue-600 text-blue-600'
              : 'border-transparent text-gray-500 hover:text-gray-800'
          "
          @click="activeTab = 'simulation-sites'"
        >
          Simulation Sites
        </button>
      </div>

      <main class="flex-1 p-8 overflow-auto">
        <!-- Loading skeleton -->
        <div v-if="loading" class="space-y-4 max-w-4xl">
          <div v-for="n in 4" :key="n" class="h-10 bg-gray-200 rounded-xl animate-pulse" />
        </div>

        <!-- ── THEME TAB ─────────────────────────────────────────────────── -->
        <template v-else-if="activeTab === 'theme'">
          <div class="max-w-4xl space-y-8">
            <!-- Theme Colors -->
            <section class="bg-white rounded-2xl border border-gray-200 overflow-hidden">
              <div class="px-6 py-4 border-b border-gray-100">
                <h2 class="text-sm font-semibold text-gray-900">Theme Colors</h2>
                <p class="text-xs text-gray-500 mt-0.5">
                  These map to CSS custom properties used throughout the platform.
                </p>
              </div>
              <div class="p-6 grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-5">
                <div v-for="field in colorFields" :key="field.key" class="flex flex-col gap-1.5">
                  <label class="text-xs font-medium text-gray-600">{{ field.label }}</label>
                  <div class="flex items-center gap-2">
                    <input
                      type="color"
                      :value="(theme as any)[field.key]"
                      class="w-8 h-8 rounded-lg border border-gray-200 cursor-pointer p-0.5 shrink-0"
                      @input="(theme as any)[field.key] = ($event.target as HTMLInputElement).value"
                    />
                    <input
                      type="text"
                      v-model="(theme as any)[field.key]"
                      class="flex-1 min-w-0 px-2 py-1.5 rounded-lg border border-gray-200 text-xs font-mono focus:outline-none focus:border-blue-400"
                      placeholder="#000000"
                    />
                  </div>
                </div>
              </div>
            </section>

            <!-- Typography & Shape -->
            <section class="bg-white rounded-2xl border border-gray-200 overflow-hidden">
              <div class="px-6 py-4 border-b border-gray-100">
                <h2 class="text-sm font-semibold text-gray-900">Typography & Shape</h2>
              </div>
              <div class="p-6 grid grid-cols-1 md:grid-cols-3 gap-5">
                <div class="flex flex-col gap-1.5">
                  <label class="text-xs font-medium text-gray-600">Font Family</label>
                  <input
                    type="text"
                    v-model="theme.font_family"
                    class="px-3 py-2 rounded-lg border border-gray-200 text-sm focus:outline-none focus:border-blue-400"
                    placeholder="Inter"
                  />
                </div>
                <div class="flex flex-col gap-1.5">
                  <label class="text-xs font-medium text-gray-600">Border Radius</label>
                  <input
                    type="text"
                    v-model="theme.border_radius"
                    class="px-3 py-2 rounded-lg border border-gray-200 text-sm focus:outline-none focus:border-blue-400"
                    placeholder="8px"
                  />
                </div>
                <div class="flex flex-col gap-1.5">
                  <label class="text-xs font-medium text-gray-600">Code Theme</label>
                  <select
                    v-model="theme.code_theme"
                    class="px-3 py-2 rounded-lg border border-gray-200 text-sm focus:outline-none focus:border-blue-400 bg-white"
                  >
                    <option value="tomorrow">Tomorrow</option>
                    <option value="dracula">Dracula</option>
                    <option value="github">GitHub</option>
                    <option value="monokai">Monokai</option>
                    <option value="nord">Nord</option>
                  </select>
                </div>
              </div>
            </section>

            <!-- Live Preview -->
            <section class="bg-white rounded-2xl border border-gray-200 overflow-hidden">
              <div class="px-6 py-4 border-b border-gray-100">
                <h2 class="text-sm font-semibold text-gray-900">Live Preview</h2>
              </div>
              <div class="p-6">
                <div
                  class="rounded-xl p-6 flex flex-col gap-4 max-w-sm"
                  :style="{
                    background: theme.background,
                    border: `1px solid ${theme.surface}`,
                    fontFamily: theme.font_family,
                  }"
                >
                  <div
                    class="rounded-lg px-6 py-8 text-center text-white text-sm font-semibold"
                    :style="{ background: theme.hero_bg }"
                  >
                    Hero Section
                  </div>
                  <p class="text-sm" :style="{ color: theme.text_primary }">
                    Sample body text.
                    <span :style="{ color: theme.text_secondary }">Secondary.</span>
                  </p>
                  <div class="flex gap-2">
                    <button
                      class="px-4 py-2 text-xs font-medium text-white"
                      :style="{
                        background: theme.brand_primary,
                        borderRadius: theme.border_radius,
                      }"
                    >
                      Primary
                    </button>
                    <button
                      class="px-4 py-2 text-xs font-medium text-white"
                      :style="{
                        background: theme.brand_secondary,
                        borderRadius: theme.border_radius,
                      }"
                    >
                      Secondary
                    </button>
                    <button
                      class="px-4 py-2 text-xs font-medium text-white"
                      :style="{ background: theme.brand_accent, borderRadius: theme.border_radius }"
                    >
                      Accent
                    </button>
                  </div>
                </div>
              </div>
            </section>

            <!-- Site Settings -->
            <section class="bg-white rounded-2xl border border-gray-200 overflow-hidden">
              <div class="px-6 py-4 border-b border-gray-100">
                <h2 class="text-sm font-semibold text-gray-900">Site Settings</h2>
              </div>
              <div class="p-6 grid grid-cols-1 md:grid-cols-2 gap-5">
                <div class="flex flex-col gap-1.5">
                  <label class="text-xs font-medium text-gray-600">Site Name</label>
                  <input
                    type="text"
                    v-model="siteSettings.site_name"
                    class="px-3 py-2 rounded-lg border border-gray-200 text-sm focus:outline-none focus:border-blue-400"
                  />
                </div>
                <div class="flex flex-col gap-1.5">
                  <label class="text-xs font-medium text-gray-600">Video Upload Limit (MB)</label>
                  <input
                    type="number"
                    v-model.number="siteSettings.video_max_upload_mb"
                    min="1"
                    max="5000"
                    class="px-3 py-2 rounded-lg border border-gray-200 text-sm focus:outline-none focus:border-blue-400"
                  />
                </div>
                <div class="flex flex-col gap-1.5 md:col-span-2">
                  <label class="text-xs font-medium text-gray-600">Site Description</label>
                  <textarea
                    v-model="siteSettings.site_description"
                    rows="2"
                    class="px-3 py-2 rounded-lg border border-gray-200 text-sm focus:outline-none focus:border-blue-400 resize-none"
                  />
                </div>
                <div class="flex items-center gap-3">
                  <button
                    type="button"
                    class="relative w-11 h-6 rounded-full transition-colors focus:outline-none"
                    :class="siteSettings.open_registration ? 'bg-blue-500' : 'bg-gray-200'"
                    @click="siteSettings.open_registration = !siteSettings.open_registration"
                  >
                    <span
                      class="absolute top-0.5 left-0.5 w-5 h-5 bg-white rounded-full shadow transition-transform"
                      :class="siteSettings.open_registration ? 'translate-x-5' : 'translate-x-0'"
                    />
                  </button>
                  <span class="text-sm text-gray-700">Open registration</span>
                  <span class="text-xs text-gray-400">(anyone can sign up)</span>
                </div>
              </div>
            </section>
          </div>
        </template>

        <!-- ── BANNERS TAB ───────────────────────────────────────────────── -->
        <template v-else-if="activeTab === 'banners'">
          <div
            v-if="banners.length === 0"
            class="flex items-center justify-center h-64 text-gray-400 text-sm"
          >
            No banners loaded.
          </div>
          <div
            v-else
            ref="bannerEditor"
            class="flex flex-col gap-4"
            @mouseenter="bannerStop"
            @mouseleave="bannerStart"
          >
            <!-- Counter -->
            <div class="flex items-center gap-3">
              <span class="text-xs font-mono text-gray-400 tracking-wider">
                FEATURED BANNERS ·
                {{ String(bannerIndex + 1).padStart(2, '0') }} /
                {{ String(banners.length).padStart(2, '0') }}
              </span>
              <div class="flex-1 h-px bg-gray-200" />
              <span v-if="isBannerDirty" class="text-xs text-orange-500 font-medium"
                >unsaved changes</span
              >
            </div>

            <!-- Banner card — pixel-match of home page layout -->
            <div
              v-if="slide"
              class="relative rounded-xl overflow-hidden bg-gray-50 border border-gray-200 grid banner-fade"
              style="grid-template-columns: 1fr minmax(0, 460px); min-height: 440px"
            >
              <!-- Media LEFT — drag & drop upload zone -->
              <div
                class="border-r border-gray-200 relative overflow-hidden transition-all"
                :class="
                  bannerDragOver
                    ? 'outline-dashed outline-2 outline-offset-[-8px] outline-blue-400'
                    : ''
                "
                @dragover.prevent="bannerDragOver = true"
                @dragleave="bannerDragOver = false"
                @drop="onBannerDrop"
              >
                <input
                  ref="bannerFileInput"
                  type="file"
                  accept="image/*,video/*"
                  class="hidden"
                  @change="onBannerFileChange"
                  @cancel="bannerPickId = null"
                />

                <!-- Uploading overlay -->
                <div
                  v-if="bannerUploading"
                  class="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-white/80 z-10"
                >
                  <span
                    class="w-7 h-7 flex items-center text-blue-500 animate-spin"
                    v-html="SVG.progress_activity"
                  ></span>
                  <span class="text-xs font-medium text-gray-500">Uploading…</span>
                </div>

                <!-- Has media (prefer local object URL preview, fall back to server URL) -->
                <template v-else-if="slide.media_url || bannerPreview[slide.id]">
                  <img
                    v-if="slide.media_type === 'image'"
                    :src="bannerPreview[slide.id] ?? slide.media_url!"
                    alt=""
                    class="w-full h-full object-cover block absolute inset-0"
                    :style="{ objectPosition: slide.media_position || 'center' }"
                  />
                  <video
                    v-else
                    :src="bannerPreview[slide.id] ?? slide.media_url!"
                    autoplay
                    loop
                    muted
                    playsinline
                    class="w-full h-full object-cover block absolute inset-0"
                    :style="{ objectPosition: slide.media_position || 'center' }"
                  />
                  <!-- Replace / Clear -->
                  <div class="absolute top-2.5 right-2.5 flex gap-1.5">
                    <button
                      type="button"
                      class="px-2 py-1 rounded bg-black/60 text-white text-[11px] backdrop-blur hover:bg-black/80 transition-colors"
                      @click="pickBannerFile"
                    >
                      Replace
                    </button>
                    <button
                      type="button"
                      class="px-2 py-1 rounded bg-black/60 text-white text-[11px] backdrop-blur hover:bg-black/80 transition-colors"
                      @click="clearBannerMedia"
                    >
                      Clear
                    </button>
                  </div>
                </template>

                <!-- Empty drop zone -->
                <template v-else>
                  <div
                    class="absolute inset-0 flex flex-col items-center justify-center gap-3"
                    style="
                      background: repeating-linear-gradient(
                        135deg,
                        #e9ecf0 0 14px,
                        rgba(80, 90, 110, 0.06) 14px 16px
                      );
                    "
                  >
                    <p class="text-[12px] text-gray-500">Drop a picture or video here</p>
                    <button
                      type="button"
                      class="px-3 py-1.5 rounded-lg bg-white border border-gray-300 text-[12px] text-gray-700 hover:border-gray-400 transition-colors"
                      @click="pickBannerFile"
                    >
                      Browse files…
                    </button>
                    <p class="text-[11px] text-gray-500">
                      JPG, PNG, WebP, MP4 or WebM. A picture without words in it crops best.
                    </p>
                    <p
                      v-if="bannerMediaErr"
                      class="absolute bottom-3 text-[12px] text-red-600 font-medium"
                    >
                      {{ bannerMediaErr }}
                    </p>
                  </div>
                </template>
              </div>

              <!-- Text RIGHT — all fields are contenteditable -->
              <div class="px-8 py-8 flex flex-col bg-white">
                <!-- kind toggle -->
                <div class="flex items-center gap-1.5 mb-3">
                  <button
                    type="button"
                    class="px-2.5 py-1 rounded text-[11px] font-semibold font-mono transition-colors"
                    :class="
                      slide.kind === 'tutorial'
                        ? 'bg-gray-900 text-white'
                        : 'bg-gray-100 text-gray-500 hover:bg-gray-200'
                    "
                    @click="patchSlide({ kind: 'tutorial' })"
                  >
                    TUTORIAL
                  </button>
                  <button
                    type="button"
                    class="px-2.5 py-1 rounded text-[11px] font-semibold font-mono transition-colors"
                    :class="
                      slide.kind === 'product'
                        ? 'bg-gray-900 text-white'
                        : 'bg-gray-100 text-gray-500 hover:bg-gray-200'
                    "
                    @click="patchSlide({ kind: 'product' })"
                  >
                    PRODUCT
                  </button>
                </div>

                <!-- title -->
                <div
                  contenteditable="true"
                  spellcheck="false"
                  class="text-[26px] leading-[1.1] font-semibold text-gray-900 mt-1 outline-none border border-transparent rounded px-1 -mx-1 hover:border-gray-200 focus:border-blue-400 focus:bg-blue-50/40 transition-colors min-h-[1em]"
                  :key="'title-' + bannerIndex"
                  @blur="patchSlide({ title: ($event.target as HTMLElement).innerText.trim() })"
                >
                  {{ slide.title }}
                </div>

                <!-- desc -->
                <div
                  contenteditable="true"
                  spellcheck="false"
                  class="text-[13.5px] leading-[1.55] text-gray-500 mt-3 outline-none border border-transparent rounded px-1 -mx-1 hover:border-gray-200 focus:border-blue-400 focus:bg-blue-50/40 transition-colors min-h-[1em]"
                  :key="'desc-' + bannerIndex"
                  @blur="patchSlide({ desc: ($event.target as HTMLElement).innerText.trim() })"
                >
                  {{ slide.desc }}
                </div>

                <!-- tag + meta row -->
                <div class="mt-4 flex flex-col gap-2">
                  <div class="flex items-center gap-2">
                    <span class="text-[11px] font-mono text-gray-500 w-10 shrink-0">tag</span>
                    <input
                      type="text"
                      :value="slide.tag"
                      aria-label="Tag"
                      class="flex-1 px-2 py-1 rounded border border-gray-200 text-xs font-mono focus:outline-none focus:border-blue-400 bg-gray-50"
                      @input="patchSlide({ tag: ($event.target as HTMLInputElement).value })"
                    />
                  </div>
                  <div class="flex items-center gap-2">
                    <span class="text-[11px] font-mono text-gray-500 w-10 shrink-0">link</span>
                    <input
                      type="text"
                      :value="slide.href"
                      aria-label="Link"
                      class="flex-1 px-2 py-1 rounded border border-gray-200 text-xs font-mono focus:outline-none focus:border-blue-400 bg-gray-50"
                      @input="patchSlide({ href: ($event.target as HTMLInputElement).value })"
                    />
                  </div>
                </div>

                <!-- Where the slide leads: checked as the home page checks it -->
                <p
                  class="mt-3 text-[12px] leading-snug"
                  :class="{
                    'text-red-600': slideTarget.state === 'missing',
                    'text-gray-500': slideTarget.state !== 'missing',
                  }"
                  role="status"
                >
                  {{ slideTarget.state === 'checking' ? 'Checking the link…' : slideTarget.text }}
                </p>

                <!-- The button: its words follow the slide's kind -->
                <div class="mt-auto pt-5 flex flex-col items-start gap-2">
                  <span
                    class="px-4 py-2.5 rounded-lg bg-white border border-gray-300 text-gray-900 text-[13px] font-semibold"
                  >
                    {{
                      slideButton(
                        slide.kind,
                        slide.kind === 'product' || !!slideTutorialSlug(slide),
                      )
                    }}
                    →
                  </span>
                  <span class="text-[12px] text-gray-500"
                    >The button and the facts under the text (minutes, price, stock) come from the
                    tutorial or part itself.</span
                  >
                </div>
              </div>
            </div>

            <!-- Slide tabs strip -->
            <div class="grid items-center gap-3" style="grid-template-columns: auto 1fr">
              <div class="flex gap-1">
                <button
                  class="w-7 h-7 rounded border border-gray-200 bg-white text-gray-600 inline-flex items-center justify-center hover:bg-gray-50 transition-colors"
                  @click="bannerGo((bannerIndex - 1 + banners.length) % banners.length)"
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
                    class="rotate-180"
                  >
                    <line x1="5" y1="12" x2="19" y2="12" />
                    <polyline points="12 5 19 12 12 19" />
                  </svg>
                </button>
                <button
                  class="w-7 h-7 rounded border border-gray-200 bg-white text-gray-600 inline-flex items-center justify-center hover:bg-gray-50 transition-colors"
                  @click="bannerGo((bannerIndex + 1) % banners.length)"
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
                    <line x1="5" y1="12" x2="19" y2="12" />
                    <polyline points="12 5 19 12 12 19" />
                  </svg>
                </button>
              </div>

              <div class="flex gap-1.5 overflow-hidden">
                <button
                  v-for="(s, i) in banners"
                  :key="s.id"
                  class="flex-1 px-1.5 md:px-2.5 py-1.5 text-center md:text-left flex flex-col gap-0.5 min-w-0 relative border-l-2 transition-colors rounded-sm"
                  :class="i === bannerIndex ? 'bg-gray-100' : 'bg-transparent hover:bg-gray-50'"
                  :style="
                    i === bannerIndex
                      ? { borderLeftColor: 'var(--brand-primary)' }
                      : { borderLeftColor: '#e5e7eb' }
                  "
                  @click="bannerGo(i)"
                >
                  <span
                    class="font-mono text-[11px] font-semibold"
                    :class="i === bannerIndex ? 'text-blue-700' : 'text-gray-500'"
                  >
                    {{ String(i + 1).padStart(2, '0')
                    }}<span class="max-md:hidden">
                      · {{ s.kind === 'product' ? 'Part' : 'Tutorial' }}</span
                    >
                  </span>
                  <span
                    class="max-md:hidden font-sans text-[12px] truncate"
                    :class="
                      i === bannerIndex
                        ? 'text-gray-900 font-semibold'
                        : 'text-gray-600 font-medium'
                    "
                  >
                    {{ s.title }}
                  </span>
                  <span class="sr-only md:hidden">, {{ s.title }}</span>
                  <span
                    v-if="i === bannerIndex"
                    class="absolute inset-x-0 bottom-0 h-0.5 banner-prog"
                    :style="{ background: 'var(--brand-primary)' }"
                  />
                </button>
              </div>
            </div>

            <!-- How the picture crops: the home page's frames, at their real proportions -->
            <div
              v-if="slide && (slide.media_url || bannerPreview[slide.id])"
              class="flex flex-wrap items-start gap-6 pt-2"
            >
              <div class="flex flex-col gap-1.5">
                <span class="text-[12px] font-medium text-gray-700">Keep in view</span>
                <div
                  class="flex gap-1"
                  role="radiogroup"
                  aria-label="Part of the picture to keep in view"
                >
                  <button
                    v-for="pos in MEDIA_POSITIONS"
                    :key="pos.value"
                    type="button"
                    role="radio"
                    :aria-checked="(slide.media_position || 'center') === pos.value"
                    class="px-2.5 py-1 rounded border text-[12px] transition-colors"
                    :class="
                      (slide.media_position || 'center') === pos.value
                        ? 'bg-gray-900 text-white border-gray-900'
                        : 'bg-white text-gray-700 border-gray-300 hover:border-gray-400'
                    "
                    @click="patchSlide({ media_position: pos.value })"
                  >
                    {{ pos.label }}
                  </button>
                </div>
              </div>
              <figure
                v-for="frame in [
                  { label: 'Phone and tablet', cls: 'w-44 aspect-[16/9]' },
                  { label: 'Computer', cls: 'w-48 aspect-[760/440]' },
                ]"
                :key="frame.label"
                class="flex flex-col gap-1.5"
              >
                <div
                  class="relative overflow-hidden rounded border border-gray-200 bg-gray-100"
                  :class="frame.cls"
                >
                  <img
                    v-if="slide.media_type === 'image'"
                    :src="bannerPreview[slide.id] ?? slide.media_url!"
                    alt=""
                    class="absolute inset-0 w-full h-full object-cover"
                    :style="{ objectPosition: slide.media_position || 'center' }"
                  />
                  <video
                    v-else
                    :src="bannerPreview[slide.id] ?? slide.media_url!"
                    muted
                    playsinline
                    class="absolute inset-0 w-full h-full object-cover"
                    :style="{ objectPosition: slide.media_position || 'center' }"
                  />
                </div>
                <figcaption class="text-[12px] text-gray-500">{{ frame.label }}</figcaption>
              </figure>
            </div>
          </div>
        </template>

        <!-- ── FONT PAIRINGS TAB ────────────────────────────────────────── -->
        <template v-else-if="activeTab === 'font-pairings'">
          <div class="max-w-4xl space-y-6">
            <!-- Add pairing form -->
            <section class="bg-white rounded-2xl border border-gray-200 overflow-hidden">
              <div class="px-6 py-4 border-b border-gray-100">
                <h2 class="text-sm font-semibold text-gray-900">Add Font Pairing</h2>
              </div>
              <div class="p-6 flex flex-wrap items-end gap-3">
                <div class="flex flex-col gap-1 flex-1 min-w-[180px]">
                  <label class="text-xs font-medium text-gray-600">Font A</label>
                  <select
                    v-model="newPairing.font_a"
                    class="px-3 py-2 rounded-lg border border-gray-200 text-sm bg-white focus:outline-none focus:border-blue-400"
                    :style="newPairing.font_a ? { fontFamily: newPairing.font_a } : {}"
                  >
                    <option value="">Select font…</option>
                    <option
                      v-for="f in FONT_OPTIONS.filter(f => f.value)"
                      :key="f.value"
                      :value="f.value"
                      :style="{ fontFamily: f.value }"
                    >
                      {{ f.label }}
                    </option>
                  </select>
                </div>
                <div class="flex flex-col gap-1 flex-1 min-w-[180px]">
                  <label class="text-xs font-medium text-gray-600">Font B</label>
                  <select
                    v-model="newPairing.font_b"
                    class="px-3 py-2 rounded-lg border border-gray-200 text-sm bg-white focus:outline-none focus:border-blue-400"
                    :style="newPairing.font_b ? { fontFamily: newPairing.font_b } : {}"
                  >
                    <option value="">Select font…</option>
                    <option
                      v-for="f in FONT_OPTIONS.filter(f => f.value)"
                      :key="f.value"
                      :value="f.value"
                      :style="{ fontFamily: f.value }"
                    >
                      {{ f.label }}
                    </option>
                  </select>
                </div>
                <div class="flex flex-col gap-1 w-24">
                  <label class="text-xs font-medium text-gray-600">Score (0–100)</label>
                  <input
                    v-model.number="newPairing.score"
                    type="number"
                    min="0"
                    max="100"
                    class="px-3 py-2 rounded-lg border border-gray-200 text-sm focus:outline-none focus:border-blue-400"
                  />
                </div>
                <button
                  :disabled="!newPairing.font_a || !newPairing.font_b || addingPairing"
                  class="px-5 py-2 rounded-lg text-sm font-medium transition-colors"
                  :class="
                    !newPairing.font_a || !newPairing.font_b || addingPairing
                      ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                      : 'bg-gray-900 text-white hover:bg-gray-700'
                  "
                  @click="addPairing"
                >
                  <span
                    v-if="addingPairing"
                    class="w-3.5 h-3.5 flex items-center animate-spin"
                    v-html="SVG.progress_activity"
                  ></span>
                  <span v-else>Add</span>
                </button>
              </div>
            </section>

            <!-- Pairings table -->
            <section class="bg-white rounded-2xl border border-gray-200 overflow-hidden">
              <div class="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
                <h2 class="text-sm font-semibold text-gray-900">All Pairings</h2>
                <span class="text-xs text-gray-400">{{ sortedPairs.length }} pairs</span>
              </div>

              <div v-if="!pairingStore.loaded" class="p-8 text-center text-gray-400 text-sm">
                <span
                  class="w-[22px] h-[22px] flex items-center animate-spin mb-2"
                  v-html="SVG.progress_activity"
                ></span>
                Loading…
              </div>

              <div
                v-else-if="sortedPairs.length === 0"
                class="p-8 text-center text-gray-400 text-sm"
              >
                No pairings yet — add one above.
              </div>

              <table v-else class="w-full text-sm">
                <thead>
                  <tr
                    class="border-b border-gray-100 text-xs font-semibold text-gray-500 uppercase tracking-wide"
                  >
                    <th class="px-6 py-3 text-left">Font A</th>
                    <th class="px-6 py-3 text-left">Font B</th>
                    <th class="px-6 py-3 text-left w-32">Score</th>
                    <th class="px-6 py-3 text-right w-28">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  <tr
                    v-for="pair in sortedPairs"
                    :key="pair.id"
                    class="border-b border-gray-50 hover:bg-gray-50 transition-colors"
                  >
                    <td class="px-6 py-3" :style="{ fontFamily: pair.font_a }">
                      {{ pair.font_a.split(',')[0].replace(/'/g, '') }}
                    </td>
                    <td class="px-6 py-3" :style="{ fontFamily: pair.font_b }">
                      {{ pair.font_b.split(',')[0].replace(/'/g, '') }}
                    </td>
                    <td class="px-6 py-3">
                      <div
                        v-if="editScoreMap[pair.id] !== undefined"
                        class="flex items-center gap-1.5"
                      >
                        <input
                          v-model.number="editScoreMap[pair.id]"
                          type="number"
                          min="0"
                          max="100"
                          class="w-16 px-2 py-0.5 rounded border border-blue-400 text-xs focus:outline-none"
                        />
                        <button
                          class="text-blue-600 hover:text-blue-800 text-xs font-medium"
                          :disabled="!!pairingSaving[pair.id]"
                          @click="saveScore(pair.id)"
                        >
                          {{ pairingSaving[pair.id] ? '…' : 'Save' }}
                        </button>
                        <button
                          class="text-gray-400 hover:text-gray-600 text-xs"
                          @click="delete editScoreMap[pair.id]"
                        >
                          Cancel
                        </button>
                      </div>
                      <span
                        v-else
                        class="inline-block px-2 py-0.5 rounded-full text-xs font-bold cursor-pointer hover:opacity-80"
                        :style="{
                          background: pairScoreBg(pair.score),
                          color: pairScoreTier(pair.score),
                        }"
                        @click="editScoreMap[pair.id] = pair.score"
                        >{{ pair.score }}</span
                      >
                    </td>
                    <td class="px-6 py-3 text-right">
                      <template v-if="deleteConfirm === pair.id">
                        <span class="text-xs text-gray-500 mr-2">Sure?</span>
                        <button
                          class="text-red-500 hover:text-red-700 text-xs font-medium mr-2"
                          @click="deletePairing(pair.id)"
                        >
                          Yes
                        </button>
                        <button
                          class="text-gray-400 hover:text-gray-600 text-xs"
                          @click="deleteConfirm = null"
                        >
                          No
                        </button>
                      </template>
                      <button
                        v-else
                        class="text-gray-400 hover:text-red-500 transition-colors"
                        @click="deleteConfirm = pair.id"
                      >
                        <span class="w-4 h-4 flex items-center" v-html="SVG.delete"></span>
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </section>
          </div>
        </template>

        <!-- ── SIMULATION SITES TAB (Security model SD-7) ───────────────── -->
        <template v-else-if="activeTab === 'simulation-sites'">
          <div class="max-w-4xl space-y-6">
            <SimulationSitesPanel @toast="showToast" />
          </div>
        </template>
      </main>
    </div>
  </AdminLayout>
</template>

<style scoped>
@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}
.animate-spin {
  animation: spin 0.8s linear infinite;
}
@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}
.animate-pulse {
  animation: pulse 1.5s ease-in-out infinite;
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.25s;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
.banner-fade {
  animation: bf 0.35s ease both;
}
.banner-prog {
  animation: bp 6.5s linear forwards;
  width: 0;
}
@keyframes bf {
  from {
    opacity: 0;
    transform: translateY(3px);
  }
  to {
    opacity: 1;
    transform: none;
  }
}
@keyframes bp {
  from {
    width: 0;
  }
  to {
    width: 100%;
  }
}
</style>
