import { describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'

vi.mock('vuetify', () => ({
  useTheme: () => ({ current: { value: { colors: { primary: '#133250', surface: '#ffffff' } } } }),
}))

const { default: ViewerComparisonTable } = await import('./ViewerComparisonTable.vue')

const tokens = document.createElement('style')
tokens.textContent = ':root { --b-ink: #0e1116; --b-card: #ffffff; --b-surface: #f8f9fb; }'
document.head.appendChild(tokens)

const stubs = {
  VChip: { props: ['color'], template: '<span class="chip" :data-color="color"><slot /></span>' },
}

function badge(colour: string, headerBg?: string) {
  const block = {
    id: 'c',
    type: 'comparison_table',
    props: {
      header_bg: headerBg,
      columns: [{ id: 'a', label: 'A', badge: 'New', badge_color: colour }],
      rows: [],
    },
  }
  return mount(ViewerComparisonTable, { props: { block } as never, global: { stubs } })
    .find('.chip')
    .attributes('data-color')
}

describe('ViewerComparisonTable tonal badges', () => {
  it('measures the text on its own 12% wash over the header, not on the bare card', () => {
    // #2e7d5b: 5.0:1 on white, 4.2:1 on its wash over the default header
    expect(badge('#2e7d5b')).toBe('var(--b-ink)')
    expect(badge('seagreen')).toBe('var(--b-ink)')
  })

  it('keeps colours that read on their wash', () => {
    expect(badge('primary')).toBe('#133250')
    expect(badge('#8b0000')).toBe('#8b0000')
  })

  it('gives white, not ink, on a dark header', () => {
    expect(badge('#2e7d5b', '#133250')).toBe('#ffffff')
  })
})
