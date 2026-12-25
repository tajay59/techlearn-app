<script setup lang="ts">
// The chosen file: a larger picture, its data, and its alt text to edit.
import { ref, watch } from 'vue'
import { type Asset, fmtAge, fmtSize, mediaUrl } from '@/composables/useAssets'

const props = defineProps<{
  asset: Asset
  retrying: boolean
  /** Whether a file can be chosen here, or only looked at */
  canUse: boolean
  saveAlt: (altText: string) => Promise<unknown>
}>()
defineEmits<{ close: []; retry: []; use: [] }>()

const altText = ref('')
const saved = ref(false)
let timer: ReturnType<typeof setTimeout> | undefined
watch(
  () => props.asset.id,
  () => {
    altText.value = props.asset.alt_text ?? ''
    saved.value = false
  },
  { immediate: true },
)

async function save() {
  if (altText.value === props.asset.alt_text) return
  await props.saveAlt(altText.value)
  saved.value = true
  clearTimeout(timer)
  timer = setTimeout(() => {
    saved.value = false
  }, 2000)
}

// Templates can't reach window globals like `navigator`, so wrap it here.
function copyId() {
  navigator.clipboard?.writeText(props.asset.id).catch(() => {
    /* clipboard blocked (e.g. non-HTTPS); ignore */
  })
}
</script>

<template>
  <section
    class="flex w-full flex-col overflow-y-auto border-b-border bg-b-card md:w-[300px] md:shrink-0 md:border-l"
    aria-label="Details"
  >
    <div class="relative grid h-[190px] shrink-0 place-items-center bg-b-surface2">
      <img
        v-if="asset.asset_type === 'image'"
        :src="mediaUrl(asset.id)"
        :alt="asset.alt_text || asset.original_name"
        class="absolute inset-0 size-full object-contain"
      />
      <video
        v-else-if="asset.asset_type === 'video'"
        :key="asset.id"
        :src="mediaUrl(asset.id)"
        controls
        class="absolute inset-0 size-full"
      />
      <AppIcon v-else icon="picture_as_pdf_outline" size="44" class="text-b-muted" />
      <button
        type="button"
        class="btn-icon absolute right-2 top-2 bg-b-card"
        title="Close detail"
        @click="$emit('close')"
      >
        <AppIcon icon="close" size="17" />
      </button>
    </div>

    <div class="flex flex-1 flex-col gap-4 p-4">
      <h3 class="break-words text-[14px] font-semibold leading-5" :title="asset.original_name">
        {{ asset.original_name }}
      </h3>
      <dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-[13px]">
        <dt class="text-b-muted">Type</dt>
        <dd class="font-mono text-[12.5px]">{{ asset.asset_type }}</dd>
        <dt class="text-b-muted">Original</dt>
        <dd class="font-mono text-[12.5px]">{{ fmtSize(asset.size_bytes) }}</dd>
        <template v-if="asset.optimized_size_bytes">
          <dt class="text-b-muted">Optimized</dt>
          <dd class="font-mono text-[12.5px]">{{ fmtSize(asset.optimized_size_bytes) }}</dd>
        </template>
        <dt class="text-b-muted">Uploaded</dt>
        <dd class="font-mono text-[12.5px]">{{ fmtAge(asset.uploaded_at) }}</dd>
        <template v-if="asset.asset_type === 'video'">
          <dt class="text-b-muted">Status</dt>
          <dd class="font-mono text-[12.5px]">{{ asset.transcode_status }}</dd>
        </template>
        <dt class="self-center text-b-muted">ID</dt>
        <dd class="flex items-center gap-1 font-mono text-[12.5px]">
          <span :title="asset.id">{{ asset.id.slice(0, 8) }}…</span>
          <button
            type="button"
            class="btn-icon -my-1.5"
            title="Copy full ID"
            aria-label="Copy full ID"
            @click="copyId"
          >
            <AppIcon icon="content_copy" size="15" />
          </button>
        </dd>
      </dl>

      <div>
        <div class="flex justify-between">
          <label class="field-label" for="picker-alt">Alt text</label>
          <span class="text-[12.5px] text-st-success" role="status">{{
            saved ? 'Saved' : ''
          }}</span>
        </div>
        <textarea
          id="picker-alt"
          v-model="altText"
          class="field resize-none"
          placeholder="Describe for accessibility…"
          rows="2"
          maxlength="500"
          @blur="save"
        />
      </div>

      <div
        v-if="asset.asset_type === 'video' && asset.transcode_status === 'failed'"
        class="rounded-brand bg-st-danger-tint p-3 text-[13px] leading-5 text-st-danger"
      >
        <p>{{ asset.error_message || 'Transcode failed' }}</p>
        <button type="button" class="btn btn-sm mt-2" :disabled="retrying" @click="$emit('retry')">
          {{ retrying ? 'Retrying…' : 'Retry transcode' }}
        </button>
      </div>

      <button v-if="canUse" type="button" class="btn mt-auto w-full" @click="$emit('use')">
        Use this asset
      </button>
    </div>
  </section>
</template>
