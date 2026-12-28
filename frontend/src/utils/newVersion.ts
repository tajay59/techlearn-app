import { shallowRef } from 'vue'
import type { Router } from 'vue-router'

/** Part of the app couldn't be loaded. After a deployment the files that an
 *  open tab still asks for are gone (or the connection is). */
export const partMissing = shallowRef(false)

export function watchForNewVersion(router: Router, go = (url: string) => location.assign(url)) {
  window.addEventListener('vite:preloadError', () => (partMissing.value = true))
  // A link then does nothing. Loading its page from the server gets the new
  // version. Not for the page that is open already: it would load for ever.
  router.onError((_error, to) => {
    if (partMissing.value && navigator.onLine && to.path !== location.pathname) go(to.fullPath)
  })
}
