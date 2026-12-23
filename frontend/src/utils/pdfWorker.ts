// pdf.js's worker. When a page is left while its PDF is still loading, the worker
// is stopped and throws "Worker was terminated" where nothing catches it (pdf.js
// 6.5). Nothing is wrong then, so that one error isn't reported.
self.addEventListener('unhandledrejection', event => {
  if (event.reason?.message === 'Worker was terminated') event.preventDefault()
})

import 'pdfjs-dist/legacy/build/pdf.worker.min.mjs'
