// Draws the specification named by the page. See scripts/build-api-reference.mjs.

// Redoc takes what follows the # for a page of its own and has none called
// "main", so the skip link moves the focus itself. This comes before Redoc is
// loaded: a reader may be quicker.
document.querySelector('.skip').addEventListener('click', event => {
  event.preventDefault()
  document.getElementById('main').focus()
})

const { init } = await import('./redoc.standalone.js')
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
