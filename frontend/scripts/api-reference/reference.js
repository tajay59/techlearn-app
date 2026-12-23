// Draws the specification named by the page. See scripts/build-api-reference.mjs.

// Redoc takes what follows the # for a page of its own and has none called
// "main", so the skip link moves the focus itself. This comes before Redoc is
// loaded: a reader may be quicker. <main> can take the focus only for this: if it
// always could, a click on any text would focus it, and Tab would then go back to
// the top of the page.
const main = document.getElementById('main')
const release = () => main.removeAttribute('tabindex')
main.addEventListener('blur', release)
main.addEventListener('pointerdown', release)
document.querySelector('.skip').addEventListener('click', event => {
  event.preventDefault()
  main.tabIndex = -1
  main.focus()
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
