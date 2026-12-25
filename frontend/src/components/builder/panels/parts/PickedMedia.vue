<script setup lang="ts">
// A picture or video from the asset library: its preview with Change and
// Remove, or a button that opens the library.
import { ref } from 'vue'
import AssetPickerDialog from '@/components/shared/AssetPickerDialog.vue'
import { useBuilderStore } from '@/stores/builder'

withDefaults(
  defineProps<{
    kind?: 'image' | 'video'
    src?: string
    current?: string
    blockId: string
    fit?: 'cover' | 'contain'
  }>(),
  { kind: 'image', src: '', current: undefined, fit: 'cover' },
)
defineEmits<{ select: [id: string]; remove: [] }>()

const builder = useBuilderStore()
const open = ref(false)
</script>

<template>
  <div>
    <div v-if="src" class="overflow-hidden rounded-brand border border-b-border">
      <video
        v-if="kind === 'video'"
        class="aspect-video w-full bg-b-surface2 object-cover"
        :src="src"
        muted
        preload="metadata"
      />
      <img
        v-else
        :src="src"
        alt=""
        class="aspect-video w-full bg-b-surface2"
        :class="fit === 'cover' ? 'object-cover' : 'object-contain'"
      />
      <div class="flex gap-1 border-t border-b-border p-1">
        <button type="button" class="btn btn-sm btn-quiet" @click="open = true">Change</button>
        <button
          type="button"
          class="btn btn-sm btn-quiet ml-auto !text-st-danger"
          @click="$emit('remove')"
        >
          Remove
        </button>
      </div>
    </div>
    <button v-else type="button" class="insp-pick" @click="open = true">
      <AppIcon :icon="kind === 'video' ? 'video_library' : 'photo_library'" size="18" />
      Choose from library
    </button>
    <AssetPickerDialog
      v-model="open"
      :types="[kind]"
      :current-value="current"
      :tutorial-id="builder.tutorialId ?? undefined"
      :block-id="blockId"
      @select="id => $emit('select', id)"
    />
  </div>
</template>
