import { mount } from '@vue/test-utils'
import { expect, it } from 'vitest'
import ChoiceBar from './ChoiceBar.vue'

const options = [
  { value: 'left', label: 'Left', icon: 'format_align_left' },
  { value: 'right', label: 'Right', icon: 'format_align_right' },
]

it('says which choice is made, and names the buttons that show only an icon', async () => {
  const bar = mount(ChoiceBar, {
    props: { label: 'Alignment', options, iconsOnly: true, modelValue: 'left' },
  })
  expect(bar.get('[role=group]').attributes('aria-label')).toBe('Alignment')
  const [left, right] = bar.findAll('button')
  expect([left.attributes('aria-label'), right.attributes('aria-label')]).toEqual(['Left', 'Right'])
  expect(left.attributes('aria-pressed')).toBe('true')

  await left.trigger('click')
  expect(bar.emitted('update:modelValue')).toBeUndefined()
  await right.trigger('click')
  expect(bar.emitted('update:modelValue')).toEqual([['right']])
})

it('clears the choice when it is optional', async () => {
  const bar = mount(ChoiceBar, {
    props: { label: 'Alignment', options, optional: true, modelValue: 'left' },
  })
  await bar.findAll('button')[0].trigger('click')
  expect(bar.emitted('update:modelValue')).toEqual([[undefined]])
})
