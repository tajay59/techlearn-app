import { watch, type WatchSource } from 'vue'

/**
 * Gives the focus back to what had it before a dialog opened. VDialog does this
 * only for an activator of its own, and most dialogs here are opened by a page.
 */
export function useFocusReturn(open: WatchSource<boolean>) {
  let before: Element | null = null
  let returning = 0
  // Before the dialog's own watchers, which move the focus into it
  watch(
    open,
    isOpen => {
      if (isOpen) {
        // Shut and opened again at once, for something else: no way back between
        cancelAnimationFrame(returning)
        before = document.activeElement
        return
      }
      // After the closing click or key has been dealt with
      returning = requestAnimationFrame(() => {
        const back = before
        before = null
        if (back instanceof HTMLElement && back.isConnected) back.focus({ preventScroll: true })
      })
    },
    { flush: 'sync' },
  )
}
