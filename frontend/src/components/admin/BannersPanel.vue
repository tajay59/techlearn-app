<script setup lang="ts">
// The slides at the top of the home page: a preview one edits in place.
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import api from '@/composables/useApi'
import { useToast } from '@/composables/useToast'
import { MEDIA_POSITIONS, slideButton, slideSku, slideTutorialSlug } from '@/utils/bannerTargets'

const toast = useToast()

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
      .get<{ data: { sku: string }[] }>('/shop/products', { params: { page: 1, per_page: 100 } })
      .then(r => new Set(r.data.data.map(p => p.sku)))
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

// ── Load and save ─────────────────────────────────────────────────────────────

const bannerSaving = ref(false)

function showToast(msg: string, type: 'ok' | 'err') {
  toast.add({ severity: type === 'ok' ? 'success' : 'error', summary: msg, life: 3000 })
}

onMounted(async () => {
  try {
    const { data } = await api.get<BannerSlide[]>('/settings/banners')
    banners.value = data
    savedBanners.value = JSON.stringify(data)
    bannerStart()
  } catch {
    /* the panel says that there are none */
  }
})
onBeforeUnmount(bannerStop)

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

defineExpose({
  dirty: isBannerDirty,
  uploading: bannerUploading,
  saving: bannerSaving,
  save: saveBanners,
})
</script>

<template>
  <div>
    <div
      v-if="banners.length === 0"
      class="panel grid h-64 place-items-center text-[14px] text-b-muted"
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
      <div class="flex items-center gap-3 text-[13px] text-b-muted">
        <span class="font-mono text-[12px]">
          {{ String(bannerIndex + 1).padStart(2, '0') }} /
          {{ String(banners.length).padStart(2, '0') }}
        </span>
        <span v-if="isBannerDirty" class="font-medium text-st-warning">unsaved changes</span>
      </div>
      <!-- The slide, laid out as on the home page -->
      <div
        v-if="slide"
        class="panel banner-fade relative grid overflow-hidden md:min-h-[440px] md:grid-cols-[minmax(0,1fr)_minmax(0,460px)]"
      >
        <!-- Media LEFT — drag & drop upload zone -->
        <div
          class="relative overflow-hidden border-b-border max-md:aspect-video max-md:border-b md:border-r"
          :class="bannerDragOver ? 'outline-dashed outline-2 -outline-offset-8 outline-brand' : ''"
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
            class="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-b-card/85 z-10"
          >
            <span class="text-[13.5px] font-medium" role="status">Uploading…</span>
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
              <button type="button" class="btn btn-sm" @click="pickBannerFile">Replace</button>
              <button type="button" class="btn btn-sm" @click="clearBannerMedia">Clear</button>
            </div>
          </template>

          <!-- Empty drop zone -->
          <template v-else>
            <div
              class="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-b-surface p-4 text-center"
            >
              <p class="text-[14px] font-medium">Drop a picture or video here</p>
              <button type="button" class="btn btn-sm" @click="pickBannerFile">
                Browse files…
              </button>
              <p class="max-w-[42ch] text-[12.5px] text-b-muted">
                JPG, PNG, WebP, MP4 or WebM. A picture without words in it crops best.
              </p>
              <p v-if="bannerMediaErr" role="alert" class="text-[13px] font-medium text-st-danger">
                {{ bannerMediaErr }}
              </p>
            </div>
          </template>
        </div>

        <!-- Text RIGHT — all fields are contenteditable -->
        <div class="flex flex-col p-5 sm:p-8">
          <div
            class="mb-3 flex self-start rounded-brand bg-b-surface2 p-0.5"
            role="group"
            aria-label="Kind of slide"
          >
            <button
              v-for="k in ['tutorial', 'product'] as const"
              :key="k"
              type="button"
              class="pick capitalize"
              :aria-pressed="slide.kind === k"
              @click="patchSlide({ kind: k })"
            >
              {{ k }}
            </button>
          </div>
          <!-- title -->
          <div
            contenteditable="true"
            spellcheck="false"
            role="textbox"
            aria-label="Title"
            class="edit display mt-1 text-[26px] font-semibold leading-[1.1]"
            :key="'title-' + bannerIndex"
            @blur="patchSlide({ title: ($event.target as HTMLElement).innerText.trim() })"
          >
            {{ slide.title }}
          </div>

          <!-- desc -->
          <div
            contenteditable="true"
            spellcheck="false"
            role="textbox"
            aria-label="Text"
            aria-multiline="true"
            class="edit mt-3 text-[14px] leading-[1.55] text-b-ink2"
            :key="'desc-' + bannerIndex"
            @blur="patchSlide({ desc: ($event.target as HTMLElement).innerText.trim() })"
          >
            {{ slide.desc }}
          </div>

          <!-- tag + meta row -->
          <div class="mt-4 flex flex-col gap-2">
            <div class="flex items-center gap-2">
              <span
                class="w-10 shrink-0 text-[13px] font-medium capitalize text-b-ink2"
                aria-hidden="true"
                >tag</span
              >
              <input
                type="text"
                :value="slide.tag"
                aria-label="Tag"
                class="field field-sm font-mono"
                @input="patchSlide({ tag: ($event.target as HTMLInputElement).value })"
              />
            </div>
            <div class="flex items-center gap-2">
              <span
                class="w-10 shrink-0 text-[13px] font-medium capitalize text-b-ink2"
                aria-hidden="true"
                >link</span
              >
              <input
                type="text"
                :value="slide.href"
                aria-label="Link"
                class="field field-sm font-mono"
                @input="patchSlide({ href: ($event.target as HTMLInputElement).value })"
              />
            </div>
          </div>

          <!-- Where the slide leads: checked as the home page checks it -->
          <p
            class="mt-3 text-[13px] leading-snug"
            :class="{
              'text-st-danger': slideTarget.state === 'missing',
              'text-b-muted': slideTarget.state !== 'missing',
            }"
            role="status"
          >
            {{ slideTarget.state === 'checking' ? 'Checking the link…' : slideTarget.text }}
          </p>

          <!-- The button: its words follow the slide's kind -->
          <div class="mt-auto pt-5 flex flex-col items-start gap-2">
            <span
              class="rounded-brand border border-b-border2 px-4 py-2.5 text-[13px] font-semibold"
            >
              {{ slideButton(slide.kind, slide.kind === 'product' || !!slideTutorialSlug(slide)) }}
              →
            </span>
            <span class="text-[12.5px] text-b-muted"
              >The button and the facts under the text (minutes, price, stock) come from the
              tutorial or part itself.</span
            >
          </div>
        </div>
      </div>

      <!-- Slide tabs strip -->
      <div class="flex items-stretch gap-3">
        <div class="flex items-center gap-1">
          <button
            type="button"
            class="btn-icon border border-b-border2"
            aria-label="Previous slide"
            @click="bannerGo((bannerIndex - 1 + banners.length) % banners.length)"
          >
            <AppIcon icon="arrow_forward" size="16" class="rotate-180" />
          </button>
          <button
            type="button"
            class="btn-icon border border-b-border2"
            aria-label="Next slide"
            @click="bannerGo((bannerIndex + 1) % banners.length)"
          >
            <AppIcon icon="arrow_forward" size="16" />
          </button>
        </div>

        <div class="flex min-w-0 flex-1 gap-1.5">
          <button
            v-for="(s, i) in banners"
            :key="s.id"
            type="button"
            class="relative flex min-w-0 flex-1 flex-col gap-0.5 overflow-hidden rounded-brand border px-1.5 py-1.5 text-center md:px-3 md:text-left"
            :class="
              i === bannerIndex
                ? 'border-b-border2 bg-b-card'
                : 'border-transparent hover:bg-b-surface2'
            "
            :aria-current="i === bannerIndex || undefined"
            @click="bannerGo(i)"
          >
            <span
              class="font-mono text-[12px]"
              :class="i === bannerIndex ? 'font-medium text-brand' : 'text-b-muted'"
            >
              {{ String(i + 1).padStart(2, '0')
              }}<span class="max-md:hidden">
                · {{ s.kind === 'product' ? 'Part' : 'Tutorial' }}</span
              >
            </span>
            <span
              class="truncate text-[13px] max-md:hidden"
              :class="i === bannerIndex ? 'font-medium text-b-ink' : 'text-b-ink2'"
            >
              {{ s.title }}
            </span>
            <span class="sr-only md:hidden">, {{ s.title }}</span>
            <span
              v-if="i === bannerIndex"
              class="banner-prog absolute inset-x-0 bottom-0 h-0.5 bg-brand"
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
          <span class="text-[13px] font-medium">Keep in view</span>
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
              class="btn btn-sm"
              :class="
                (slide.media_position || 'center') === pos.value
                  ? '!border-brand !bg-brand/8 !text-brand'
                  : ''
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
            class="relative overflow-hidden rounded-brand border border-b-border bg-b-surface2"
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
          <figcaption class="text-[12.5px] text-b-muted">{{ frame.label }}</figcaption>
        </figure>
      </div>
    </div>
  </div>
</template>

<style scoped>
.edit {
  margin-inline: -8px;
  padding: 2px 8px;
  border: 1px solid transparent;
  border-radius: var(--chip-radius);
}
.edit:hover {
  border-color: var(--b-border-2);
}
.edit:focus {
  border-color: var(--focus-ring);
  outline: none;
}
.banner-fade {
  animation: banner-fade 0.2s ease-out both;
}
.banner-prog {
  transform-origin: left;
  animation: banner-prog 6.5s linear forwards;
}
@keyframes banner-fade {
  from {
    opacity: 0;
  }
}
@keyframes banner-prog {
  from {
    transform: scaleX(0);
  }
}
@media (prefers-reduced-motion: reduce) {
  .banner-fade,
  .banner-prog {
    animation: none;
  }
}
</style>
