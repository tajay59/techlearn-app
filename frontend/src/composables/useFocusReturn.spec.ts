import { nextTick, ref } from 'vue'
import { expect, it } from 'vitest'
import { useFocusReturn } from './useFocusReturn'

const frame = () => new Promise(resolve => requestAnimationFrame(resolve))

it('gives the focus back when the dialog closes', async () => {
  document.body.innerHTML = '<button id="opener"></button><input id="field">'
  const [opener, field] = ['opener', 'field'].map(id => document.getElementById(id)!)
  const open = ref(false)
  useFocusReturn(open)
  opener.focus()
  open.value = true
  field.focus()
  await nextTick()
  open.value = false
  await frame()
  expect(document.activeElement).toBe(opener)

  // The opener may be gone, a deleted row's button say
  open.value = true
  opener.remove()
  field.focus()
  open.value = false
  await frame()
  expect(document.activeElement).toBe(field)
})
