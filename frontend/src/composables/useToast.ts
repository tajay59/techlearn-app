// Short messages at the bottom right of the window (design brief 5.4, 6).
//
// The messages wait here, not in the component that shows them, so one sent while
// that component is still loading isn't lost. ToastHost.vue, in the app shell, loads
// when the first page that may send a message is set up.

import { ref, shallowRef } from 'vue'

export interface ToastMessage {
  /** What it reports. An error interrupts a screen reader, the others don't. */
  severity?: 'success' | 'info' | 'warn' | 'error'
  summary: string
  detail?: string
  /** How long it stays, in milliseconds. It waits while pointed at or focused. */
  life?: number
}

/** Messages not shown yet, oldest first. ToastHost.vue takes them from here. */
export const toastQueue = ref<ToastMessage[]>([])

/** Whether some page may send messages, so that the app shell loads the host. */
export const toastsUsed = shallowRef(false)

export function useToast() {
  toastsUsed.value = true
  return {
    add(message: ToastMessage) {
      toastQueue.value = [...toastQueue.value, message]
    },
  }
}
