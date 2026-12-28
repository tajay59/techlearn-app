import { watch, type WatchSource } from 'vue'

/**
 * Gives the focus back to what had it before a dialog opened. VDialog does this
 * only for an activator of its own, and most dialogs here are opened by a page.
 */
export function useFocusReturn(open: WatchSource<boolean>) {
  let before: Element | null = null
  // Before the dialog's own watchers, which move the focus into it
  watch(
    open,
    isOpen => {
      if (isOpen) {
        before = document.activeElement
        return
      }
      const back = before
      before = null
      // After the closing click or key has been dealt with
      requestAnimationFrame(() => {
        if (back instanceof HTMLElement && back.isConnected) back.focus({ preventScroll: true })
      })
    },
    { flush: 'sync' },
  )
}
