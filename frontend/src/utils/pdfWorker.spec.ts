import { expect, it, vi } from 'vitest'

vi.mock('pdfjs-dist/legacy/build/pdf.worker.min.mjs', () => ({}))

function rejected(reason: unknown) {
  const event = Object.assign(new Event('unhandledrejection', { cancelable: true }), { reason })
  self.dispatchEvent(event)
  return event
}

it('keeps quiet about a PDF that was left while it loaded, and nothing else', async () => {
  await import('./pdfWorker')
  expect(rejected(new Error('Worker was terminated')).defaultPrevented).toBe(true)
  expect(rejected(new Error('Invalid PDF structure')).defaultPrevented).toBe(false)
  expect(rejected(undefined).defaultPrevented).toBe(false)
})
