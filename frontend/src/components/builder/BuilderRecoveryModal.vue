<script setup lang="ts">
import { computed, ref } from 'vue'
import { useBuilderStore } from '@/stores/builder'

const builder = useBuilderStore()

const show = computed(() => builder.pendingRecovery !== null)

const savedAgo = computed(() => {
  const ts = builder.pendingRecovery?.savedAt
  if (!ts) return ''
  const diff = Math.round((Date.now() - ts) / 1000)
  if (diff < 60) return `${diff}s ago`
  if (diff < 3600) return `${Math.round(diff / 60)}m ago`
  return `${Math.round(diff / 3600)}h ago`
})

const loadFailed = ref(false)
async function discard() {
  loadFailed.value = false
  try {
    await builder.discardIDBAndLoad()
  } catch {
    loadFailed.value = true
  }
}
</script>

<template>
  <!-- persistent: the choice decides which copy is kept, so nothing else closes it -->
  <VDialog
    :model-value="show"
    max-width="460"
    persistent
    aria-labelledby="recovery-title"
    aria-describedby="recovery-text"
  >
    <VCard class="p-6 !text-b-ink">
      <h2 id="recovery-title" class="display text-[18px] font-semibold leading-6">
        Unsaved local changes found
      </h2>
      <p id="recovery-text" class="mt-3 text-[14px] leading-6 text-b-ink2">
        You have local edits from <strong class="font-semibold text-b-ink">{{ savedAgo }}</strong>
        that were never synced to the server. Would you like to resume from where you left off, or
        discard them and load the last saved version?
      </p>
      <p
        v-if="loadFailed"
        class="mt-3 rounded-brand bg-st-danger-tint px-3 py-2 text-[13.5px] leading-5 text-st-danger"
        role="alert"
      >
        The saved version didn't load. Your local edits are still here: try again, or resume them.
      </p>
      <div class="mt-6 flex flex-col gap-2">
        <button type="button" class="btn btn-primary w-full" @click="builder.resumeFromIDB()">
          Resume local edits
        </button>
        <button type="button" class="btn w-full" @click="discard()">
          Discard &amp; load server version
        </button>
      </div>
    </VCard>
  </VDialog>
</template>
