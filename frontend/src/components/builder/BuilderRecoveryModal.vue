<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useBuilderStore } from '@/stores/builder'
import { whoSaved } from '@/utils/newerVersion'

const builder = useBuilderStore()
const auth = useAuthStore()

const show = computed(() => builder.pendingRecovery !== null)
watch(show, now => now && builder.lookForNewer(), { immediate: true })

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
  <Teleport to="body">
    <Transition name="modal-fade">
      <div v-if="show" class="recovery-backdrop">
        <div class="recovery-modal">
          <div class="recovery-icon">
            <AppIcon icon="history" />
          </div>

          <h2 class="recovery-title">Unsaved local changes found</h2>
          <p class="recovery-body">
            You have local edits from <strong>{{ savedAgo }}</strong> that were never synced to the
            server. Would you like to resume from where you left off, or discard them and load the
            last saved version?
          </p>

          <p v-if="builder.newerVersion" class="recovery-body recovery-newer" role="status">
            <strong>There is a newer version on the server:</strong>
            {{ whoSaved(builder.newerVersion, auth.user?.id) }}. Your local edits don't have what
            changed in it. If you resume them, you are asked again before they go on top.
          </p>

          <p v-if="loadFailed" class="recovery-body recovery-error" role="alert">
            The saved version didn't load. Your local edits are still here: try again, or resume
            them.
          </p>

          <div class="recovery-actions">
            <button class="recovery-btn recovery-btn--discard" @click="discard()">
              Discard &amp; load server version
            </button>
            <button class="recovery-btn recovery-btn--resume" @click="builder.resumeFromIDB()">
              Resume local edits
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.recovery-backdrop {
  position: fixed;
  inset: 0;
  z-index: 9999;
  background: rgba(0, 0, 0, 0.55);
  display: flex;
  align-items: center;
  justify-content: center;
  backdrop-filter: blur(3px);
}
.recovery-modal {
  background: white;
  border-radius: 1rem;
  padding: 2rem;
  max-width: 440px;
  width: 90%;
  box-shadow: 0 24px 64px rgba(0, 0, 0, 0.18);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1rem;
  text-align: center;
}
.recovery-icon {
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: #fef3c7;
  display: flex;
  align-items: center;
  justify-content: center;
}
.recovery-icon .app-icon {
  font-size: 26px;
  color: #d97706;
}
.recovery-title {
  font-size: 1rem;
  font-weight: 700;
  color: #111827;
  margin: 0;
}
.recovery-body {
  font-size: 0.875rem;
  color: #6b7280;
  line-height: 1.6;
  margin: 0;
}
.recovery-body strong {
  color: #374151;
}
.recovery-newer {
  padding: 0.625rem 0.75rem;
  border-radius: 0.625rem;
  background: var(--st-warning-tint);
  color: var(--b-ink);
}
.recovery-error {
  color: var(--st-danger);
}
.recovery-actions {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  width: 100%;
  margin-top: 0.5rem;
}
.recovery-btn {
  width: 100%;
  padding: 0.625rem 1rem;
  border-radius: 0.625rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  border: none;
  transition: all 0.15s;
}
.recovery-btn--resume {
  background: #1d4ed8;
  color: white;
}
.recovery-btn--resume:hover {
  background: #1e40af;
}
.recovery-btn--discard {
  background: #f3f4f6;
  color: #374151;
}
.recovery-btn--discard:hover {
  background: #e5e7eb;
}

.modal-fade-enter-active,
.modal-fade-leave-active {
  transition: opacity 0.2s;
}
.modal-fade-enter-from,
.modal-fade-leave-to {
  opacity: 0;
}
</style>
