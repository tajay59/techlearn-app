<script setup lang="ts">
// Shows the messages of useToast(). The app shell has the only one.
import { onMounted, shallowRef, watch } from 'vue'
import { useDisplay } from 'vuetify'
import { toastQueue, type ToastMessage } from '@/composables/useToast'

const LOOK = {
  success: { icon: 'check_circle', colour: 'text-st-success' },
  info: { icon: 'info', colour: 'text-st-info' },
  warn: { icon: 'warning', colour: 'text-st-warning' },
  error: { icon: 'error', colour: 'text-st-danger' },
}

// Vuetify's queue puts every field of an item on its snackbar, so an item carries
// only a key; the message itself is looked up.
interface Item {
  'data-toast': number
  timeout: number
}
const messages = new Map<number, ToastMessage>()
const items = shallowRef<Item[]>([])
let last = 0

function take(waiting: ToastMessage[]) {
  if (!waiting.length) return
  toastQueue.value = []
  items.value = [
    ...items.value,
    ...waiting.map(message => {
      messages.set(++last, message)
      messages.delete(last - 50) // long gone from the screen
      return { 'data-toast': last, timeout: message.life ?? 4000 }
    }),
  ]
}
// Only once Vuetify's queue is there: it shows what is added to its list, and
// would leave out a message that was already in it.
onMounted(() => watch(toastQueue, take, { immediate: true }))

// On a phone the page's buttons are at the bottom, so messages go to the top
const { xs } = useDisplay()

const message = (item: unknown) => messages.get((item as Item)['data-toast'])
const look = (item: unknown) => LOOK[message(item)?.severity ?? 'info']
</script>

<template>
  <VSnackbarQueue
    v-model="items"
    :location="xs ? 'top' : 'bottom end'"
    display-strategy="overflow"
    total-visible="4"
    closable
    color="surface"
    rounded="brand"
    content-class="toast elevation-4"
  >
    <template #text="{ item }">
      <!-- An error interrupts a screen reader; the wrapper Vuetify makes only waits its turn -->
      <div
        class="flex items-start gap-2.5"
        :role="message(item)?.severity === 'error' ? 'alert' : undefined"
      >
        <AppIcon
          :icon="look(item).icon"
          size="18"
          class="mt-px shrink-0"
          :class="look(item).colour"
        />
        <div class="min-w-0 text-[13px] leading-5">
          <p class="font-semibold text-b-ink">{{ message(item)?.summary }}</p>
          <p v-if="message(item)?.detail" class="text-b-muted break-words">
            {{ message(item)?.detail }}
          </p>
        </div>
      </div>
    </template>
    <template #actions="{ props }">
      <VBtn icon size="small" density="comfortable" aria-label="Close" v-bind="props">
        <AppIcon icon="close" size="18" />
      </VBtn>
    </template>
  </VSnackbarQueue>
</template>

<style scoped>
:deep(.toast) {
  border: 1px solid var(--b-border);
  min-width: min(320px, calc(100vw - 16px));
  max-width: 420px;
  letter-spacing: normal;
}
</style>
