import { beforeEach, describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import { createPinia, setActivePinia } from 'pinia'
import { useThemeStore } from '@/stores/theme'

vi.mock('vuetify', () => ({
  useTheme: () => ({ current: { value: { colors: { primary: '#133250', surface: '#ffffff' } } } }),
}))

const { default: ViewerButton } = await import('./ViewerButton.vue')

// The tokens as assets/main.css makes them, with a light brand colour to start.
const tokens = document.createElement('style')
tokens.textContent =
  ':root { --b-ink: #0e1116; --b-surface: #f8f9fb; --brand-light: #fbbc04; --brand-primary: var(--brand-light); }'
document.head.appendChild(tokens)

const stubs = {
  VBtn: { template: '<button class="btn"><slot /></button>' },
  AppIcon: { template: '<i />' },
}
const WHITE = ['#ffffff', 'rgb(255, 255, 255)']

beforeEach(() => {
  setActivePinia(createPinia())
  document.documentElement.removeAttribute('style')
})

describe('ViewerButton text on a token colour', () => {
  it('is chosen again when the site theme sets the token after the first render', async () => {
    const block = {
      id: 'b',
      type: 'button',
      props: { label: 'Go', color: 'var(--brand-primary)', variant: 'flat' },
    }
    const button = mount(ViewerButton, { props: { block } as never, global: { stubs } }).find(
      '.btn',
    ).element as HTMLElement
    expect(button.getAttribute('style')).toContain('var(--b-ink)') // ink on the light one

    useThemeStore().inject({ brand_primary: '#133250' }) // the site's dark one arrives
    await nextTick()
    expect(WHITE).toContain(button.style.color)
  })
})

describe('ViewerButton corners', () => {
  const corners = (rounded?: string) =>
    mount(ViewerButton, {
      props: { block: { id: 'b', type: 'button', props: { label: 'Go', rounded } } } as never,
      global: {
        stubs: { ...stubs, VBtn: { props: ['rounded'], template: '<b>{{ rounded }}</b>' } },
      },
    }).text()

  it('are the ones the author chose', () => {
    expect(corners('pill')).toBe('9999px')
    expect(corners('0')).toBe('0px')
  })

  it('are left to the site theme without a choice', () => {
    expect(corners()).toBe('')
  })
})
