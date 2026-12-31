import { mount } from '@vue/test-utils'
import { defineComponent } from 'vue'
import { expect, it } from 'vitest'
import FontField from './FontField.vue'

const VAutocomplete = defineComponent({
  props: ['modelValue', 'items'],
  emits: ['update:modelValue'],
  template: '<input />',
})
const field = (modelValue: string) =>
  mount(FontField, {
    props: { modelValue, placeholder: 'Inherit' },
    global: { stubs: { VAutocomplete, VListItem: true, AppIcon: true } },
  })

it('shows and flags a font no longer offered', () => {
  const w = field('Pacifico, cursive')
  const picker = w.getComponent(VAutocomplete)
  expect(picker.props('modelValue')).toBe('Pacifico, cursive')
  expect(picker.props('items')[0]).toEqual({ label: 'Pacifico', value: 'Pacifico, cursive' })
  const note = w.get('p')
  expect(note.text()).toContain('Pacifico is no longer offered')
  expect(picker.attributes('aria-describedby')).toBe(note.attributes('id'))
})

it('says nothing of an offered font, and empties to an empty string', async () => {
  const w = field('Lato, sans-serif')
  expect(w.find('p').exists()).toBe(false)
  await w.getComponent(VAutocomplete).vm.$emit('update:modelValue', null)
  expect(w.emitted('update:modelValue')).toEqual([['']])
})
