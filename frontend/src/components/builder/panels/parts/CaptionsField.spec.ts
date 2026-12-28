import { flushPromises, mount } from '@vue/test-utils'
import { expect, it } from 'vitest'
import { CAPTIONS_MAX_BYTES } from '@/utils/captions'
import CaptionsField from './CaptionsField.vue'

const field = (captions = '') =>
  mount(CaptionsField, {
    props: { captions },
    global: { stubs: { AppIcon: true, VSelect: true } },
  })

async function choose(part: ReturnType<typeof field>, text: string) {
  const input = part.get('input')
  Object.defineProperty(input.element, 'files', {
    value: [new File([text], 'a.srt')],
    configurable: true,
  })
  await input.trigger('change')
  await flushPromises()
}

it('takes a captions file, and says why it refuses another', async () => {
  const part = field()
  await choose(part, 'Notes')
  expect(part.get('[role=alert]').text()).toContain('no captions in this file')
  await choose(part, 'x'.repeat(CAPTIONS_MAX_BYTES + 1))
  expect(part.get('[role=alert]').text()).toContain('too large')
  expect(part.emitted('captions')).toBeUndefined()
  await choose(part, '1\n00:00:01,000 --> 00:00:02,000\nHello\n')
  expect(part.find('[role=alert]').exists()).toBe(false)
  expect(part.emitted('captions')).toEqual([
    ['WEBVTT\n\n1\n00:00:01.000 --> 00:00:02.000\nHello\n'],
  ])
})

it('says how many there are, and removes them', async () => {
  const part = field('WEBVTT\n\n00:01.000 --> 00:02.000\nHello\n')
  expect(part.text()).toContain('1 caption')
  await part.get('[aria-label="Remove captions"]').trigger('click')
  expect(part.emitted('captions')).toEqual([['']])
})
