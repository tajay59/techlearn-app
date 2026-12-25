<script setup lang="ts">
// A background video, the picture phones show instead, and how it plays.
import PickedMedia from './PickedMedia.vue'
import SwitchRow from './SwitchRow.vue'

defineProps<{
  blockId: string
  video?: string
  poster?: string
  autoplay: boolean
  muted: boolean
  loop: boolean
}>()
defineEmits<{
  video: [id: string]
  poster: [id: string | undefined]
  autoplay: [on: boolean]
  muted: [on: boolean]
  loop: [on: boolean]
}>()
const media = (id?: string) => (id ? `/media/${id}` : '')
</script>

<template>
  <div class="space-y-4">
    <div>
      <div class="insp-label">Video file</div>
      <PickedMedia
        kind="video"
        :block-id="blockId"
        :src="media(video)"
        :current="video ?? undefined"
        @select="id => $emit('video', id)"
        @remove="$emit('video', '')"
      />
    </div>
    <div>
      <div class="insp-label">Poster image (mobile fallback)</div>
      <PickedMedia
        :block-id="blockId"
        :src="media(poster)"
        :current="poster ?? undefined"
        @select="id => $emit('poster', id)"
        @remove="$emit('poster', undefined)"
      />
    </div>
    <div>
      <SwitchRow label="Autoplay" :on="autoplay" @change="v => $emit('autoplay', v)" />
      <SwitchRow label="Muted" :on="muted" @change="v => $emit('muted', v)" />
      <SwitchRow label="Loop" :on="loop" @change="v => $emit('loop', v)" />
    </div>
  </div>
</template>
