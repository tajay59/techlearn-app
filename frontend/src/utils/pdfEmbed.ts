// The PDF viewer component with pdf.js's worker as one of the site's own
// files. The component's default build starts the worker from a data: address,
// which the script policy (nginx.conf) blocks. Import this module only with
// import(), so pages without a PDF don't download pdf.js.
import VuePdfEmbed, { GlobalWorkerOptions } from 'vue-pdf-embed/dist/index.essential.mjs'
import workerUrl from 'pdfjs-dist/legacy/build/pdf.worker.min.mjs?worker&url'

GlobalWorkerOptions.workerSrc = workerUrl

export default VuePdfEmbed
