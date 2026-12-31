<script setup lang="ts">
import { computed, onUnmounted, ref, watch } from 'vue'
import { CAPTION_LANGUAGES } from '@/utils/captions'
import { videoEmbed } from '@/utils/safeUrl'

// Vue turns an absent switch into "off"; a video has controls unless told otherwise.
const props = withDefaults(
  defineProps<{
    sourceType?: string
    embedUrl?: string
    assetId?: string
    posterAssetId?: string
    controls?: boolean
    autoplay?: boolean
    loop?: boolean
    muted?: boolean
    aspectRatio?: string
    videoHeight?: string
    videoBorderRadius?: string
    caption?: string
    captions?: string
    captionsLanguage?: string
    credits?: string
    bgOverride?: string
    wrapperPadding?: string
    wrapperPaddingTop?: string
    wrapperPaddingRight?: string
    wrapperPaddingBottom?: string
    wrapperPaddingLeft?: string
    wrapperMargin?: string
    wrapperMarginTop?: string
    wrapperMarginRight?: string
    wrapperMarginBottom?: string
    wrapperMarginLeft?: string
    borderWidth?: string
    borderStyle?: string
    borderColor?: string
    borderRadius?: string
  }>(),
  { sourceType: 'external', controls: true },
)

// The captions are text in the page; <track> wants an address
const captionsUrl = ref<string>()
watch(
  () => props.captions,
  vtt => {
    if (captionsUrl.value) URL.revokeObjectURL(captionsUrl.value)
    captionsUrl.value = vtt ? URL.createObjectURL(new Blob([vtt], { type: 'text/vtt' })) : undefined
  },
  { immediate: true },
)
onUnmounted(() => captionsUrl.value && URL.revokeObjectURL(captionsUrl.value))
const language = computed(
  () => CAPTION_LANGUAGES.find(l => l.value === props.captionsLanguage) ?? CAPTION_LANGUAGES[0],
)

const isEmbed = computed(() => props.sourceType === 'embed' || props.sourceType === 'external')
const isAsset = computed(() => props.sourceType === 'asset' || props.sourceType === 'local')
// Only YouTube's no-cookie player and Vimeo's player are framed, at an
// address rebuilt from the video's ID (Security model TH-61).
const playerUrl = computed(() => (isEmbed.value ? videoEmbed(props.embedUrl) : undefined))
const isYoutube = computed(() => !!playerUrl.value?.startsWith('https://www.youtube-nocookie.com/'))
const isVimeo = computed(() => !!playerUrl.value?.startsWith('https://player.vimeo.com/'))
const isUnsupported = computed(() => isEmbed.value && !!props.embedUrl?.trim() && !playerUrl.value)

// The file can't be fetched or played, such as while it is still being converted
const failed = ref(false)
watch(
  () => props.assetId,
  () => (failed.value = false),
)

// The players need their own scripts and storage; they run on their own
// origin, never TechLearn's (ADR-0010 is about author code).
const PLAYER_SANDBOX =
  'allow-scripts allow-same-origin allow-presentation allow-popups allow-popups-to-escape-sandbox'

const ASPECT_MAP: Record<string, string> = {
  '16:9': '16/9',
  '4:3': '4/3',
  '9:16': '9/16',
  '1:1': '1/1',
}

const videoWrapperStyle = computed(() => {
  const s: Record<string, string> = { width: '100%', overflow: 'hidden', backgroundColor: 'black' }
  if (props.videoBorderRadius) s.borderRadius = props.videoBorderRadius
  const ar = props.aspectRatio ?? '16:9'
  if (ar === 'custom') {
    s.height = props.videoHeight || '360px'
  } else {
    s.aspectRatio = ASPECT_MAP[ar] ?? '16/9'
  }
  return s
})

const outerStyle = computed(() => {
  const s: Record<string, string> = {}
  if (props.wrapperMarginTop) s.marginTop = props.wrapperMarginTop
  if (props.wrapperMarginRight) s.marginRight = props.wrapperMarginRight
  if (props.wrapperMarginBottom) s.marginBottom = props.wrapperMarginBottom
  if (props.wrapperMarginLeft) s.marginLeft = props.wrapperMarginLeft
  if (props.wrapperMargin && !Object.keys(s).length) s.margin = props.wrapperMargin
  return s
})

const shellStyle = computed(() => {
  const s: Record<string, string> = {}
  if (props.bgOverride) s.backgroundColor = props.bgOverride
  if (props.borderWidth) {
    s.borderWidth = props.borderWidth
    s.borderStyle = props.borderStyle || 'solid'
    if (props.borderColor) s.borderColor = props.borderColor
  }
  if (props.borderRadius) s.borderRadius = props.borderRadius
  if (props.wrapperPaddingTop) s.paddingTop = props.wrapperPaddingTop
  if (props.wrapperPaddingRight) s.paddingRight = props.wrapperPaddingRight
  if (props.wrapperPaddingBottom) s.paddingBottom = props.wrapperPaddingBottom
  if (props.wrapperPaddingLeft) s.paddingLeft = props.wrapperPaddingLeft
  if (props.wrapperPadding && !s.paddingTop) s.padding = props.wrapperPadding
  return s
})
</script>

<template>
  <div :style="outerStyle">
    <div :style="shellStyle">
      <!-- Video player -->
      <div :style="videoWrapperStyle">
        <!-- YouTube iframe. The permissions list stays on one line, as
             YouTube publishes it: Prettier would split it over lines. -->
        <!-- prettier-ignore-attribute allow -->
        <iframe
          v-if="isYoutube"
          :title="caption || 'Video'"
          :src="playerUrl"
          :sandbox="PLAYER_SANDBOX"
          referrerpolicy="strict-origin-when-cross-origin"
          class="w-full h-full"
          style="border: 0"
          allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
          allowfullscreen
        />

        <!-- Vimeo iframe -->
        <iframe
          v-else-if="isVimeo"
          :title="caption || 'Video'"
          :src="playerUrl"
          :sandbox="PLAYER_SANDBOX"
          referrerpolicy="strict-origin-when-cross-origin"
          class="w-full h-full"
          style="border: 0"
          allow="autoplay; fullscreen; picture-in-picture"
          allowfullscreen
        />

        <!-- Any other address isn't framed -->
        <div
          v-else-if="isUnsupported"
          class="w-full h-full flex flex-col items-center justify-center gap-2 text-white px-4 text-center"
        >
          <AppIcon icon="videocam_off" class="text-4xl opacity-60" />
          <span class="text-[13px]"
            >This video can't be shown: only YouTube and Vimeo videos can be embedded.</span
          >
        </div>

        <!-- The file isn't there yet, or this browser can't play it -->
        <div
          v-else-if="isAsset && assetId && failed"
          role="status"
          class="w-full h-full flex flex-col items-center justify-center gap-2 text-white px-4 text-center"
        >
          <AppIcon icon="videocam_off" class="text-4xl opacity-60" />
          <span class="text-[13px]"
            >This video can't be played at the moment. If it's new, try again in a few
            minutes.</span
          >
        </div>

        <!-- Self-hosted asset video -->
        <video
          v-else-if="isAsset && assetId"
          :src="`/media/${assetId}`"
          :poster="posterAssetId ? `/media/${posterAssetId}` : undefined"
          :controls="controls"
          :autoplay="autoplay"
          :loop="loop"
          :muted="autoplay || muted"
          class="w-full h-full object-contain"
          @error="failed = true"
        >
          <!-- Keyed: a browser keeps the old captions when only the address changes -->
          <track
            v-if="captionsUrl"
            :key="captionsUrl"
            kind="captions"
            :src="captionsUrl"
            :srclang="language.value"
            :label="language.label"
            default
          />
        </video>

        <!-- Empty state -->
        <div
          v-else
          class="w-full h-full flex flex-col items-center justify-center gap-2 text-white"
        >
          <AppIcon icon="play_circle" class="text-4xl opacity-60" />
          <span class="text-[13px]">No video source set</span>
        </div>
      </div>

      <!-- Caption -->
      <p v-if="caption" class="mt-2.5 text-center text-[13px] text-b-muted">{{ caption }}</p>

      <!-- Credits -->
      <p v-if="credits" class="mt-1 text-right text-[12px] text-b-muted">
        {{ credits }}
      </p>
    </div>
  </div>
</template>
