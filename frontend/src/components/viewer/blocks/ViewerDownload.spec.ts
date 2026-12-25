import { mount } from '@vue/test-utils'
import { expect, it } from 'vitest'
import ViewerDownload from './ViewerDownload.vue'

const savedAs = (props: Record<string, string>) =>
  mount(ViewerDownload, {
    props: { assetId: 'a1', ...props },
    global: { stubs: { AppIcon: true } },
  })
    .get('a')
    .attributes('download')

it.each([
  [{ filename: 'wiring.pdf', label: 'Wiring plan' }, 'wiring.pdf'],
  [{ label: 'Wiring plan' }, 'Wiring plan'],
  [{ label: 'Plan v1.2 / final' }, 'Plan v1 2 final'],
  [{ label: '...' }, 'download'],
  [{}, 'download'],
])('saves the file of %o as %s', (props, name) => {
  expect(savedAs(props as Record<string, string>)).toBe(name)
})
