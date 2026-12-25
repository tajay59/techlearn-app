import { expect, it } from 'vitest'
import { toastQueue, toastsUsed, useToast } from './useToast'

it('keeps messages in order until something shows them', () => {
  expect(toastsUsed.value).toBe(false)
  const toast = useToast()
  expect(toastsUsed.value).toBe(true) // so the app shell loads what shows them
  toast.add({ severity: 'error', summary: 'Save failed', detail: 'No connection', life: 5000 })
  useToast().add({ summary: 'Saved' })
  expect(toastQueue.value.map(m => m.summary)).toEqual(['Save failed', 'Saved'])
})
