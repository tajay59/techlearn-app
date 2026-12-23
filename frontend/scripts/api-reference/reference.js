// Draws the specification named by the page. See scripts/build-api-reference.mjs.
import { init } from './redoc.standalone.js'

const element = document.getElementById('reference')
init(
  element.dataset.spec,
  {
    // Redoc would report its use to its makers; TechLearn's pages report nothing.
    disableTelemetry: true,
    // No "Open in ChatGPT" and similar links to other sites.
    navigation: { actions: { hide: true } },
    hideDownloadButtons: true,
    router: 'hash',
    scrollYOffset: () => document.querySelector('.bar').offsetHeight,
  },
  element,
)
