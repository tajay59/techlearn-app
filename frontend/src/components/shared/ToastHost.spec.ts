import { mount } from '@vue/test-utils'
import { afterEach, expect, it, vi } from 'vitest'
import { defineComponent, h, nextTick, watch } from 'vue'
import { toastQueue, useToast } from '@/composables/useToast'

vi.mock('vuetify', () => ({ useDisplay: () => ({ xs: false }) }))
const { default: ToastHost } = await import('./ToastHost.vue')

// As Vuetify's: it notices a longer list, not what is in the list at the start.
const shown: number[] = []
const VSnackbarQueue = defineComponent({
  props: { modelValue: { type: Array, required: true } },
  setup(props) {
    watch(
      () => props.modelValue.length,
      n => shown.push(n),
    )
    return () => h('div')
  },
})

afterEach(() => {
  shown.length = 0
  toastQueue.value = []
})

it('shows a message that was sent before it was loaded, and the next one', async () => {
  const toast = useToast()
  toast.add({ summary: 'Not allowed', severity: 'error' })
  mount(ToastHost, { global: { stubs: { VSnackbarQueue } } })
  await nextTick()
  expect(shown).toEqual([1])
  expect(toastQueue.value).toEqual([])
  toast.add({ summary: 'Saved' })
  await nextTick()
  await nextTick()
  expect(shown).toEqual([1, 2])
})
